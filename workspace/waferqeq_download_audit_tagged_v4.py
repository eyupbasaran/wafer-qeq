"""Download and audit the exact WaferQEq G1-S v4 tagged artifact."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import ssl
import stat
import urllib.parse
import urllib.request
import zipfile
from io import BytesIO


REPOSITORY = "eyupbasaran/wafer-qeq"
ARTIFACT_ID = 8725953882
EXPECTED_SIZE = 113666
EXPECTED_SHA256 = "75b8ac663c29c796586cd22a2c22114f1dd2686163faf8a6089ff1bfe37a63e7"
EXPECTED_MEMBERS = (
    "exp016-g1-source-v4.receipt.json",
    "exp016-g1-source-v4.junit.xml",
    "exp016-g1-source-v4.stdout.txt",
    "exp016-g1-source-v4.stderr.txt",
    "exp016-g1-source-v4.outer-result.json",
    "exp016-g1-source-v4.external.sha256",
    "exp016-g1-host-provenance.txt",
    "exp016-g1-installed-packages.txt",
)
EXPECTED_DIGESTED = EXPECTED_MEMBERS[:5]
CONTRACT_SHA256 = "52f8d941a58eec09b956953054b0182e3f28e9789722611beeaf95d51ea52934"
MANIFEST_SHA256 = "d0c00d3e360b136e5264a93e111b6e1f744a90307807cd574e082447f1df86d9"
INVENTORY_SHA256 = "d34ecb0f5fdd47f44696544a0531a2fc5f539c93a045da6c63f74843e3aa04ca"
TUPLES_SHA256 = "7eda094246327e46dacd99b5c2ea215ac5f385588e7e0817f932ece81ed2d4ea"
HEX64 = re.compile(r"[0-9a-f]{64}")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def strict_json(payload: bytes) -> dict[str, object]:
    def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise RuntimeError(f"duplicate JSON key: {key!r}")
            result[key] = value
        return result

    value = json.loads(
        payload.decode("utf-8"),
        object_pairs_hook=unique_object,
        parse_constant=lambda token: (_ for _ in ()).throw(
            RuntimeError(f"non-finite JSON value: {token}")
        ),
    )
    if not isinstance(value, dict):
        raise RuntimeError("top-level JSON value is not an object")
    return value


def download(token: str) -> bytes:
    url = (
        f"https://api.github.com/repos/{REPOSITORY}/"
        f"actions/artifacts/{ARTIFACT_ID}/zip"
    )
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "waferqeq-local-tagged-v4-audit",
        },
        method="GET",
    )
    request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(
        request,
        timeout=30,
        context=ssl.create_default_context(),
    ) as response:
        final = urllib.parse.urlparse(response.geturl())
        if (
            response.status != 200
            or final.scheme != "https"
            or not final.hostname
            or final.username is not None
            or final.password is not None
        ):
            raise RuntimeError("unsafe artifact response or redirect")
        payload = response.read(EXPECTED_SIZE + 1)
    if len(payload) != EXPECTED_SIZE or sha256(payload) != EXPECTED_SHA256:
        raise RuntimeError("raw artifact identity mismatch")
    return payload


def audit_archive(payload: bytes) -> dict[str, bytes]:
    members: dict[str, bytes] = {}
    total_size = 0
    with zipfile.ZipFile(BytesIO(payload), mode="r") as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        if len(infos) != 8 or len(set(names)) != 8 or set(names) != set(EXPECTED_MEMBERS):
            raise RuntimeError("artifact member closure mismatch")
        for info in infos:
            name = info.filename
            pure = PurePosixPath(name)
            file_type = (info.external_attr >> 16) & 0o170000
            if (
                "\\" in name
                or pure.is_absolute()
                or pure.parts != (name,)
                or name in {".", ".."}
                or info.is_dir()
                or info.flag_bits & 0x1
                or file_type not in {0, stat.S_IFREG}
                or not 0 <= info.file_size <= 16 * 1024 * 1024
            ):
                raise RuntimeError(f"unsafe ZIP member: {name!r}")
            total_size += info.file_size
            if total_size > 32 * 1024 * 1024:
                raise RuntimeError("artifact uncompressed-size bound exceeded")
            member = archive.read(info)
            if len(member) != info.file_size:
                raise RuntimeError(f"short ZIP member: {name!r}")
            members[name] = member

    digest_text = members["exp016-g1-source-v4.external.sha256"].decode("ascii")
    if not digest_text.endswith("\n"):
        raise RuntimeError("external digest ledger is not LF-terminated")
    lines = digest_text.splitlines()
    if len(lines) != 5:
        raise RuntimeError("external digest ledger row count differs")
    for line, expected_name in zip(lines, EXPECTED_DIGESTED, strict=True):
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9._-]+)", line)
        if (
            match is None
            or match.group(2) != expected_name
            or match.group(1) != sha256(members[expected_name])
        ):
            raise RuntimeError(f"external digest row mismatch: {expected_name}")
    return members


def audit_records(members: dict[str, bytes]) -> None:
    receipt = strict_json(members["exp016-g1-source-v4.receipt.json"])
    outer = strict_json(members["exp016-g1-source-v4.outer-result.json"])
    authorization = outer.get("authorization")
    if (
        receipt.get("schema") != "waferqeq.exp016.g1-linux-source-gate-receipt.v2"
        or receipt.get("status") != "pass"
        or receipt.get("outcome") != "source-gate-passed"
        or receipt.get("source_only") is not True
        or receipt.get("errors") != []
        or outer.get("schema")
        != "waferqeq.exp016.g1-linux-source-gate-outer-result.v1"
        or outer.get("status") != "verified"
        or outer.get("passed") != 558
        or outer.get("contract_file_sha256") != CONTRACT_SHA256
        or outer.get("source_inventory_sha256") != INVENTORY_SHA256
        or outer.get("testcase_tuples_sha256") != TUPLES_SHA256
        or outer.get("receipt_sha256")
        != sha256(members["exp016-g1-source-v4.receipt.json"])
        or not isinstance(authorization, dict)
        or set(authorization)
        != {
            "compile_promotion",
            "compiler_observation",
            "performance_claim",
            "simulator_launch",
            "timing_analysis",
            "wse_launch",
        }
        or any(value is not False for value in authorization.values())
    ):
        raise RuntimeError("receipt or outer-result qualification fields differ")
    source_inventory = receipt.get("source_inventory")
    if not isinstance(source_inventory, dict):
        raise RuntimeError("receipt source inventory is missing")
    for role in ("pre", "post"):
        record = source_inventory.get(role)
        if (
            not isinstance(record, dict)
            or record.get("entry_count") != 219
            or record.get("manifest_sha256") != MANIFEST_SHA256
            or record.get("records_sha256") != INVENTORY_SHA256
            or record.get("workspace_inventory_equal") is not True
        ):
            raise RuntimeError(f"receipt {role} source inventory differs")
    if source_inventory.get("pre_post_equal") is not True:
        raise RuntimeError("receipt pre/post source inventory differs")


def main() -> None:
    root = Path(os.environ["WAFERQEQ_TAGGED_ARTIFACT_ROOT"])
    if root.exists() or root.is_symlink():
        raise RuntimeError(f"artifact root is not fresh: {root}")
    root.mkdir(mode=0o700)
    payload = download(os.environ["WAFERQEQ_GH_TOKEN"])
    members = audit_archive(payload)
    audit_records(members)

    archive_path = root / "artifact-8725953882.zip"
    archive_path.write_bytes(payload)
    evidence_dir = root / "evidence"
    evidence_dir.mkdir(mode=0o700)
    for name in EXPECTED_MEMBERS:
        (evidence_dir / name).write_bytes(members[name])

    print(
        f"artifact_id={ARTIFACT_ID} size={len(payload)} "
        f"sha256={sha256(payload)} members={len(members)}"
    )
    for name in EXPECTED_MEMBERS:
        print(f"{name} size={len(members[name])} sha256={sha256(members[name])}")


if __name__ == "__main__":
    main()
