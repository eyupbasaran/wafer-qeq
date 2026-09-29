from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess


BASE = Path(__file__).resolve().parent
ROOT = BASE / "wafer-qeq-g1-v2"
HEAD = "ff4c483ff65623b959ea6fb80da7bc47398e2fd1"
PARENT_V2 = "21509899c06e5c7de04e7535b368f2ba3db80915"
PARENT_G1 = "6690c1571445c067ae705d8c18ea8cb67495e21b"
CONTRACT_PATH = "provenance/d0/exp016-d0-compiler-observation-contract-v3.json"
MANIFEST_PATH = "provenance/d0/exp016-d0-source-manifest-v3.jsonl"
CONTRACT_SHA = "a7192ae26321bb600a15b3ed403f4bdb727aaeaa326f4dde9b0b5d915a4f9d97"
MANIFEST_SHA = "7aad776f4345cd77fe84afdc029cfb81b93de56296001c2066390851ac5a559f"
RECORDS_SHA = "b2b3b2de2aebffd7d4223cc96e7b5665c2194cb18d813491f2ebf0e25f7dc743"
STAGED_PATHS = {
    CONTRACT_PATH,
    MANIFEST_PATH,
    "tests/test_experiment016_d0_source_gate.py",
}
CONTROL_PATHS = {
    "g1l_collector": "tools/run_exp016_g1l_host_qualification.py",
    "g1l_contract": "experiments/016_generic_csl_backend/g1l_contract.py",
    "g1l_frozen_contract": "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json",
    "g1l_verifier": "tools/verify_exp016_g1l_host_qualification_receipt.py",
    "importer": "experiments/016_generic_csl_backend/observe_compile_v2.py",
    "parser": "experiments/016_generic_csl_backend/compiler_facts_v2.py",
    "receipt_contract_module": (
        "experiments/016_generic_csl_backend/d0_contract.py"
    ),
    "runner": "tools/run_exp016_d0_compiler_observation.py",
    "source_manifest_builder": "tools/build_exp016_g1_source_manifest.py",
    "verifier": "tools/verify_exp016_d0_compiler_observation_receipt.py",
    "version_probe": "tools/exp016_cslc_version_probe_v1",
    "worker": "experiments/016_generic_csl_backend/compile_development.py",
}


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


assert git("rev-parse", "HEAD").decode("ascii").strip() == HEAD
assert git("rev-parse", "HEAD^").decode("ascii").strip() == PARENT_V2
assert not git("diff", "--name-only")
assert not git("ls-files", "--others", "--exclude-standard")
status = git("status", "--porcelain=v1", "--untracked-files=all").decode(
    "utf-8"
).splitlines()
assert len(status) == len(STAGED_PATHS) == 3
assert all(line[:2] == "M " for line in status)
assert {line[3:] for line in status} == STAGED_PATHS

index: dict[str, tuple[str, str]] = {}
for item in git("ls-files", "--stage", "-z").split(b"\0"):
    if not item:
        continue
    prefix, path_raw = item.split(b"\t", 1)
    mode_raw, blob_raw, stage_raw = prefix.split(b" ")
    assert stage_raw == b"0"
    path = path_raw.decode("utf-8")
    assert path not in index
    index[path] = (mode_raw.decode("ascii"), blob_raw.decode("ascii"))
assert len(index) == 247

contract_raw = git("show", f":{CONTRACT_PATH}")
contract = json.loads(contract_raw)
assert contract_raw == canonical(contract) + b"\n"
assert hashlib.sha256(contract_raw).hexdigest() == CONTRACT_SHA
repository = contract["repository"]
allowlist = repository["parent_v4_diff_allowlist"]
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

manifest_raw = git("show", f":{MANIFEST_PATH}")
assert manifest_raw.endswith(b"\n") and b"\r" not in manifest_raw
assert hashlib.sha256(manifest_raw).hexdigest() == MANIFEST_SHA
rows = [json.loads(line) for line in manifest_raw.decode("ascii").splitlines()]
header, records = rows[0], rows[1:]
assert header["entry_count"] == len(records) == 245
assert header["records_sha256"] == RECORDS_SHA
assert header["control_paths_excluded_from_records"] == [
    CONTRACT_PATH,
    MANIFEST_PATH,
]
assert repository["source_manifest_sha256"] == MANIFEST_SHA
assert repository["source_manifest_records_sha256"] == RECORDS_SHA
assert repository["source_manifest_size_bytes"] == len(manifest_raw) == 43538
assert repository["source_manifest_entry_count"] == len(records)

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
executables = [record["path"] for record in records if record["mode"] == "100755"]
assert executables == ["tools/exp016_cslc_version_probe_v1"]

bindings = repository["control_bindings"]
assert set(bindings) == set(CONTROL_PATHS)
for role, relative in CONTROL_PATHS.items():
    mode, blob = index[relative]
    payload = git("cat-file", "blob", blob)
    assert bindings[role] == {
        "mode_octal": "0755" if role == "version_probe" else "0644",
        "path": relative,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }
    assert mode == ("100755" if role == "version_probe" else "100644")

print(
    json.dumps(
        {
            "allowlist_count": len(allowlist),
            "contract_sha256": CONTRACT_SHA,
            "index_path_count": len(index),
            "index_tree": git("write-tree").decode("ascii").strip(),
            "manifest_records": len(records),
            "manifest_sha256": MANIFEST_SHA,
            "sole_executable": executables[0],
            "staged_paths": len(STAGED_PATHS),
        },
        sort_keys=True,
    )
)
