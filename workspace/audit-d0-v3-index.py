from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess


BASE = Path(__file__).resolve().parent
ROOT = BASE / "wafer-qeq-g1-v2"
PARENT_G1 = "6690c1571445c067ae705d8c18ea8cb67495e21b"
PARENT_V2 = "21509899c06e5c7de04e7535b368f2ba3db80915"
CONTRACT_PATH = "provenance/d0/exp016-d0-compiler-observation-contract-v3.json"
MANIFEST_PATH = "provenance/d0/exp016-d0-source-manifest-v3.jsonl"


def git(*arguments: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(ROOT), *arguments])


def canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


assert git("rev-parse", "HEAD").decode("ascii").strip() == PARENT_V2
assert not git("diff", "--name-only")
status_lines = git("status", "--porcelain=v1", "--untracked-files=all").decode(
    "utf-8"
).splitlines()
assert len(status_lines) == 17
assert all(line[:2] in {"A ", "M "} for line in status_lines)

contract_raw = (ROOT / CONTRACT_PATH).read_bytes()
contract = json.loads(contract_raw)
assert contract_raw == canonical(contract) + b"\n"
allowlist = contract["repository"]["parent_v4_diff_allowlist"]
assert allowlist == sorted(set(allowlist)) and len(allowlist) == 26

diff_rows = [
    line.split("\t")
    for line in git(
        "diff",
        "--cached",
        "--name-status",
        "--no-renames",
        PARENT_G1,
    )
    .decode("utf-8")
    .splitlines()
]
assert len(diff_rows) == 26
assert all(row[0] == "A" and len(row) == 2 for row in diff_rows)
assert sorted(row[1] for row in diff_rows) == allowlist

raw_index = git("ls-files", "--stage", "-z")
index: dict[str, tuple[str, str]] = {}
for item in raw_index.split(b"\0"):
    if not item:
        continue
    prefix, path_raw = item.split(b"\t", 1)
    mode_raw, blob_raw, stage_raw = prefix.split(b" ")
    path = path_raw.decode("utf-8")
    mode = mode_raw.decode("ascii")
    blob = blob_raw.decode("ascii")
    assert stage_raw == b"0"
    assert path not in index
    assert mode in {"100644", "100755"}
    index[path] = (mode, blob)
assert len(index) == 247

manifest_raw = (ROOT / MANIFEST_PATH).read_bytes()
rows = [json.loads(line) for line in manifest_raw.decode("ascii").splitlines()]
header, records = rows[0], rows[1:]
assert manifest_raw.endswith(b"\n") and b"\r" not in manifest_raw
assert header["entry_count"] == len(records) == 245
assert header["control_paths_excluded_from_records"] == [
    CONTRACT_PATH,
    MANIFEST_PATH,
]
assert hashlib.sha256(manifest_raw).hexdigest() == (
    contract["repository"]["source_manifest_sha256"]
)
assert header["records_sha256"] == (
    contract["repository"]["source_manifest_records_sha256"]
)

expected_paths = sorted(set(index) - {CONTRACT_PATH, MANIFEST_PATH})
assert [record["path"] for record in records] == expected_paths
for record in records:
    mode, blob = index[record["path"]]
    payload = git("cat-file", "blob", blob)
    assert record == {
        "mode": mode,
        "path": record["path"],
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }

executable = [record["path"] for record in records if record["mode"] == "100755"]
assert executable == ["tools/exp016_cslc_version_probe_v1"]
assert not git("diff", "--name-only")
print(
    json.dumps(
        {
            "allowlist_count": len(allowlist),
            "index_path_count": len(index),
            "index_tree": git("write-tree").decode("ascii").strip(),
            "manifest_records": len(records),
            "sole_executable": executable[0],
        },
        sort_keys=True,
    )
)
