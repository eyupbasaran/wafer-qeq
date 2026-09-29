from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile
import xml.etree.ElementTree as ET


BASE = Path(__file__).resolve().parent
REPO = BASE / "wafer-qeq-g1-v2"
ZIP_ROOT = BASE / "wafer-qeq-d0-v3-pretag-zips-30493650672"
EXTRACTED_ROOT = BASE / "wafer-qeq-d0-v3-pretag-artifacts-30493650672"
HEAD = "1e5e9efa97ee1c2c75ca785e7e824aff79c243a8"
TREE = "b0578401815bb35aeb9d409a0fd2ef33e9c5696d"
RUN_ID = 30493650672
CONTRACT_SHA = "a7192ae26321bb600a15b3ed403f4bdb727aaeaa326f4dde9b0b5d915a4f9d97"
MANIFEST_SHA = "7aad776f4345cd77fe84afdc029cfb81b93de56296001c2066390851ac5a559f"
RECORDS_SHA = "b2b3b2de2aebffd7d4223cc96e7b5665c2194cb18d813491f2ebf0e25f7dc743"
ARTIFACTS = {
    1: {
        "id": 8740726424,
        "digest": "f87ffa408f7baf6684cc2d0e3351046b4e513d71e150e9d535de32e2a28e84ee",
        "size": 48410,
        "job_id": 90717313541,
    },
    2: {
        "id": 8740726476,
        "digest": "185737e02e5f5a34ae4214386f5f00f19bae52a825f46d18d583d7fd3e11c507",
        "size": 48410,
        "job_id": 90717313505,
    },
    3: {
        "id": 8740726914,
        "digest": "7e5e32602eaeb5533d71bea1981f60e8466f6ba0e5989f16d504cde5ddeed754",
        "size": 48410,
        "job_id": 90717313518,
    },
}
STEM = "exp016-d0-source-v3"
EXPECTED_NAMES = (
    f"{STEM}.receipt.json",
    f"{STEM}.junit.xml",
    f"{STEM}.stdout.txt",
    f"{STEM}.stderr.txt",
    f"{STEM}.outer-result.json",
    f"{STEM}.external.sha256",
    "exp016-d0-source-host-provenance.txt",
    "exp016-d0-source-installed-packages.txt",
)
DIGEST_NAMES = EXPECTED_NAMES[:5]
EXPECTED_PACKAGES = (
    b"Pygments==2.20.0\n"
    b"iniconfig==2.3.0\n"
    b"numpy==2.4.6\n"
    b"packaging==26.2\n"
    b"pip==24.0\n"
    b"pluggy==1.6.0\n"
    b"pytest==9.1.1\n"
    b"ruff==0.16.0\n"
    b"scipy==1.17.1\n"
)


def sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii") + b"\n"


def artifact_name(replica: int) -> str:
    return (
        f"exp016-d0-source-v3-pretag-replica-{replica}-"
        f"{HEAD}-{RUN_ID}-1"
    )


summaries: dict[int, dict[str, object]] = {}
for replica, metadata in ARTIFACTS.items():
    name = artifact_name(replica)
    zip_path = ZIP_ROOT / f"artifact-{metadata['id']}.zip"
    archive_payload = zip_path.read_bytes()
    assert len(archive_payload) == metadata["size"]
    assert sha(archive_payload) == metadata["digest"]

    members: dict[str, bytes] = {}
    total = 0
    with zipfile.ZipFile(zip_path, "r") as archive:
        infos = archive.infolist()
        assert len(infos) == len(EXPECTED_NAMES)
        assert len({info.filename for info in infos}) == len(infos)
        assert {info.filename for info in infos} == set(EXPECTED_NAMES)
        for info in infos:
            pure = PurePosixPath(info.filename)
            assert "\\" not in info.filename
            assert not pure.is_absolute()
            assert pure.parts == (info.filename,)
            assert info.filename not in {".", ".."}
            assert not info.is_dir()
            assert info.flag_bits & 0x1 == 0
            file_type = (info.external_attr >> 16) & 0o170000
            assert file_type in {0, stat.S_IFREG}
            assert 0 <= info.file_size <= 16 * 1024 * 1024
            total += info.file_size
            assert total <= 64 * 1024 * 1024
            payload = archive.read(info)
            assert len(payload) == info.file_size
            members[info.filename] = payload

    extracted = EXTRACTED_ROOT / name
    assert extracted.is_dir()
    assert {path.name for path in extracted.iterdir()} == set(EXPECTED_NAMES)
    for member_name, payload in members.items():
        path = extracted / member_name
        assert path.is_file() and not path.is_symlink()
        assert path.read_bytes() == payload

    ledger = members[f"{STEM}.external.sha256"].decode("ascii")
    assert ledger.endswith("\n")
    ledger_lines = ledger.splitlines()
    assert len(ledger_lines) == len(DIGEST_NAMES)
    for line, member_name in zip(ledger_lines, DIGEST_NAMES, strict=True):
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9._-]+)", line)
        assert match is not None
        assert match.group(2) == member_name
        assert match.group(1) == sha(members[member_name])

    receipt_payload = members[f"{STEM}.receipt.json"]
    outer_payload = members[f"{STEM}.outer-result.json"]
    receipt = json.loads(receipt_payload)
    outer = json.loads(outer_payload)
    assert receipt_payload == canonical(receipt)
    assert outer_payload == canonical(outer)
    assert receipt["schema"] == "waferqeq.experiment016.d0-source-gate-receipt.v1"
    assert receipt["version"] == 1
    assert receipt["status"] == "pass"
    assert receipt["outcome"] == "source-qualified"
    assert receipt["mode"] == "pretag"
    assert receipt["source_only"] is True
    assert receipt["errors"] == []
    assert all(value is False for value in receipt["authority"].values())
    assert receipt["contract"]["identity"] == {
        "mode_octal": "0644",
        "path": (
            "/home/runner/work/wafer-qeq/wafer-qeq/provenance/d0/"
            "exp016-d0-compiler-observation-contract-v3.json"
        ),
        "sha256": CONTRACT_SHA,
        "size_bytes": 12490,
    }
    assert [item["name"] for item in receipt["commands"]] == [
        "ruff-check",
        "ruff-format-check",
        "pytest",
    ]
    for item in receipt["commands"]:
        assert item["launched"] is True
        assert item["returncode"] == 0
        assert item["timed_out"] is False
        assert item["execution_error"] is None
        assert item["cleanup_error"] is None
        assert item["signal"] is None
        assert item["shell"] is False
    git_pre = receipt["repository"]["git_pre"]
    git_post = receipt["repository"]["git_post"]
    assert git_pre == git_post
    assert git_pre["clean"] is True
    assert git_pre["diff_matches"] is True
    assert git_pre["exact_tags"] == []
    assert git_pre["head"] == HEAD
    assert git_pre["tree"] == TREE
    assert git_pre["mode"] == "pretag"
    assert git_pre["origin"] == "https://github.com/eyupbasaran/wafer-qeq.git"
    assert git_pre["parent_g1s_tag"] == "private-g1-exp016-source-v4"
    assert git_pre["parent_g1s_tag_object"] == (
        "1954d4da2979b12153c5404548ad7753a5a7e402"
    )
    assert git_pre["parent_g1s_commit"] == (
        "6690c1571445c067ae705d8c18ea8cb67495e21b"
    )
    assert git_pre["parent_g1s_tree"] == (
        "3fabe660644a0c54d6e4ff2752fbf107105d2e6d"
    )
    assert git_pre["parent_g1s_is_ancestor"] is True
    source_pre = receipt["source_inventory"]["pre"]
    source_post = receipt["source_inventory"]["post"]
    assert source_pre == source_post
    assert source_pre == {
        "entry_count": 245,
        "path": "provenance/d0/exp016-d0-source-manifest-v3.jsonl",
        "records_sha256": RECORDS_SHA,
        "sha256": MANIFEST_SHA,
        "size_bytes": 43538,
        "workspace_inventory_equal": True,
    }
    assert receipt["source_inventory"]["pre_post_equal"] is True

    assert receipt["stdout"]["sha256"] == sha(members[f"{STEM}.stdout.txt"])
    assert receipt["stdout"]["size_bytes"] == len(
        members[f"{STEM}.stdout.txt"]
    )
    assert receipt["stderr"]["sha256"] == sha(members[f"{STEM}.stderr.txt"])
    assert receipt["stderr"]["size_bytes"] == 0
    assert members[f"{STEM}.stderr.txt"] == b""
    assert receipt["junit"]["sha256"] == sha(members[f"{STEM}.junit.xml"])
    assert receipt["junit"]["size_bytes"] == len(members[f"{STEM}.junit.xml"])

    junit_root = ET.fromstring(members[f"{STEM}.junit.xml"])
    assert int(junit_root.attrib["tests"]) == 198
    assert int(junit_root.attrib["failures"]) == 0
    assert int(junit_root.attrib["errors"]) == 0
    assert int(junit_root.attrib["skipped"]) == 0

    receipt_sha = sha(receipt_payload)
    outer_sha = sha(outer_payload)
    assert outer == {
        "authority": receipt["authority"],
        "contract_sha256": CONTRACT_SHA,
        "head": HEAD,
        "junit_sha256": sha(members[f"{STEM}.junit.xml"]),
        "live_workspace_verified": True,
        "manifest_sha256": MANIFEST_SHA,
        "mode": "pretag",
        "receipt_sha256": receipt_sha,
        "schema": "waferqeq.experiment016.d0-source-gate-verification.v1",
        "source_qualified": True,
        "status": "qualified",
        "stderr_sha256": sha(members[f"{STEM}.stderr.txt"]),
        "stdout_sha256": sha(members[f"{STEM}.stdout.txt"]),
        "tree": TREE,
        "verification_mode": "live-workspace",
        "version": 1,
    }
    provenance = members["exp016-d0-source-host-provenance.txt"].decode("utf-8")
    assert "SCHEMA=waferqeq.exp016.d0-source-host-provenance.v1\n" in provenance
    assert "QUALIFYING=false\n" in provenance
    assert f"MATRIX_REPLICA={replica}\n" in provenance
    assert "GITHUB_REPOSITORY=eyupbasaran/wafer-qeq\n" in provenance
    assert "GITHUB_EVENT_NAME=push\n" in provenance
    assert "GITHUB_REF=refs/heads/agent/private-d0-exp016-source-v3\n" in provenance
    assert f"GITHUB_SHA={HEAD}\n" in provenance
    assert f"GITHUB_RUN_ID={RUN_ID}\n" in provenance
    assert "GITHUB_RUN_ATTEMPT=1\n" in provenance
    assert members["exp016-d0-source-installed-packages.txt"] == EXPECTED_PACKAGES

    summaries[replica] = {
        "artifact_digest": f"sha256:{metadata['digest']}",
        "artifact_id": metadata["id"],
        "artifact_name": name,
        "artifact_size_bytes": metadata["size"],
        "job_id": metadata["job_id"],
        "junit_sha256": sha(members[f"{STEM}.junit.xml"]),
        "outer_result_sha256": outer_sha,
        "receipt_sha256": receipt_sha,
    }

bindings = {}
for field, relative in {
    "contract-sha256": (
        "provenance/d0/exp016-d0-compiler-observation-contract-v3.json"
    ),
    "source-manifest-sha256": (
        "provenance/d0/exp016-d0-source-manifest-v3.jsonl"
    ),
    "protocol-sha256": (
        "experiments/016_generic_csl_backend/"
        "D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
    ),
    "workflow-sha256": ".github/workflows/exp016-d0-source-v3.yml",
    "pretag-workflow-sha256": (
        ".github/workflows/exp016-d0-source-v3-pretag.yml"
    ),
}.items():
    bindings[field] = sha((REPO / relative).read_bytes())

assert bindings["contract-sha256"] == CONTRACT_SHA
assert bindings["source-manifest-sha256"] == MANIFEST_SHA
print(
    json.dumps(
        {
            "bindings": bindings,
            "designated_outer_result_sha256": summaries[1][
                "outer_result_sha256"
            ],
            "designated_receipt_sha256": summaries[1]["receipt_sha256"],
            "replicas": summaries,
            "run_attempt": 1,
            "run_id": RUN_ID,
            "status": "qualified",
        },
        sort_keys=True,
    )
)
