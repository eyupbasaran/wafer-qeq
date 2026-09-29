from __future__ import annotations

import hashlib
import json
from pathlib import Path


BASE = Path(__file__).resolve().parent
ROOT = BASE / "wafer-qeq-g1-v2"
SOURCE = ROOT / "provenance/d0/exp016-d0-compiler-observation-contract-v2.json"
MANIFEST = ROOT / "provenance/d0/exp016-d0-source-manifest-v3.jsonl"
OUTPUT = BASE / "exp016-d0-compiler-observation-contract-v3.generated.json"

ALLOWLIST = [
    ".github/workflows/exp016-d0-source-v1-pretag.yml",
    ".github/workflows/exp016-d0-source-v1.yml",
    ".github/workflows/exp016-d0-source-v2-pretag.yml",
    ".github/workflows/exp016-d0-source-v2.yml",
    ".github/workflows/exp016-d0-source-v3-pretag.yml",
    ".github/workflows/exp016-d0-source-v3.yml",
    "experiments/016_generic_csl_backend/D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md",
    "experiments/016_generic_csl_backend/d0_contract.py",
    "provenance/d0/exp016-d0-compiler-observation-contract-v1.json",
    "provenance/d0/exp016-d0-compiler-observation-contract-v2.json",
    "provenance/d0/exp016-d0-compiler-observation-contract-v3.json",
    "provenance/d0/exp016-d0-source-manifest-v1.jsonl",
    "provenance/d0/exp016-d0-source-manifest-v2.jsonl",
    "provenance/d0/exp016-d0-source-manifest-v3.jsonl",
    "provenance/d0/exp016-d0-source-v1-hosted-pretag-failure-record-v1.json",
    "provenance/d0/exp016-d0-source-v2-hosted-pretag-failure-record-v1.json",
    "tests/test_experiment016_d0_contract.py",
    "tests/test_experiment016_d0_receipt_verifier.py",
    "tests/test_experiment016_d0_runner.py",
    "tests/test_experiment016_d0_source_controls.py",
    "tests/test_experiment016_d0_source_gate.py",
    "tests/test_experiment016_d0_source_receipt_verifier.py",
    "tools/run_exp016_d0_compiler_observation.py",
    "tools/run_exp016_d0_source_gate.py",
    "tools/verify_exp016_d0_compiler_observation_receipt.py",
    "tools/verify_exp016_d0_source_receipt.py",
]

CONTROL_PATHS = {
    "g1l_collector": "tools/run_exp016_g1l_host_qualification.py",
    "g1l_contract": "experiments/016_generic_csl_backend/g1l_contract.py",
    "g1l_frozen_contract": "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json",
    "g1l_verifier": "tools/verify_exp016_g1l_host_qualification_receipt.py",
    "importer": "experiments/016_generic_csl_backend/observe_compile_v2.py",
    "parser": "experiments/016_generic_csl_backend/compiler_facts_v2.py",
    "receipt_contract_module": "experiments/016_generic_csl_backend/d0_contract.py",
    "runner": "tools/run_exp016_d0_compiler_observation.py",
    "source_manifest_builder": "tools/build_exp016_g1_source_manifest.py",
    "verifier": "tools/verify_exp016_d0_compiler_observation_receipt.py",
    "version_probe": "tools/exp016_cslc_version_probe_v1",
    "worker": "experiments/016_generic_csl_backend/compile_development.py",
}


def strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def main() -> None:
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    source_raw = SOURCE.read_bytes()
    contract = json.loads(
        source_raw.decode("ascii"),
        object_pairs_hook=strict_object,
        parse_constant=lambda item: (_ for _ in ()).throw(ValueError(item)),
    )
    if source_raw != canonical(contract) + b"\n":
        raise ValueError("v2 contract is not canonical")

    manifest_raw = MANIFEST.read_bytes()
    if b"\r" in manifest_raw or not manifest_raw.endswith(b"\n"):
        raise ValueError("manifest line endings differ")
    rows = [
        json.loads(
            line,
            object_pairs_hook=strict_object,
            parse_constant=lambda item: (_ for _ in ()).throw(ValueError(item)),
        )
        for line in manifest_raw.decode("ascii").splitlines()
    ]
    header = rows[0]
    if header["entry_count"] != 245 or len(rows) != 246:
        raise ValueError("manifest entry count differs")
    if header["control_paths_excluded_from_records"] != [
        "provenance/d0/exp016-d0-compiler-observation-contract-v3.json",
        "provenance/d0/exp016-d0-source-manifest-v3.jsonl",
    ]:
        raise ValueError("manifest exclusions differ")
    executable = [row for row in rows[1:] if row["mode"] == "100755"]
    if len(executable) != 1 or executable[0]["path"] != CONTROL_PATHS["version_probe"]:
        raise ValueError("manifest executable closure differs")

    repository = contract["repository"]
    repository.update(
        {
            "parent_v4_diff_allowlist": ALLOWLIST,
            "qualification_tag": "private-d0-exp016-qualified-v3",
            "source_manifest_entry_count": header["entry_count"],
            "source_manifest_path": (
                "provenance/d0/exp016-d0-source-manifest-v3.jsonl"
            ),
            "source_manifest_records_sha256": header["records_sha256"],
            "source_manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
            "source_manifest_size_bytes": len(manifest_raw),
            "source_tag": "private-d0-exp016-source-v3",
        }
    )
    bindings: dict[str, dict[str, object]] = {}
    for role, relative in sorted(CONTROL_PATHS.items()):
        payload = (ROOT / relative).read_bytes()
        bindings[role] = {
            "mode_octal": "0755" if role == "version_probe" else "0644",
            "path": relative,
            "sha256": hashlib.sha256(payload).hexdigest(),
            "size_bytes": len(payload),
        }
    repository["control_bindings"] = bindings

    if ALLOWLIST != sorted(set(ALLOWLIST)):
        raise ValueError("allowlist is not exact/sorted")
    if set(bindings) != set(CONTROL_PATHS):
        raise ValueError("control binding roles differ")
    payload = canonical(contract) + b"\n"
    OUTPUT.write_bytes(payload)
    print(
        json.dumps(
            {
                "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
                "output": str(OUTPUT),
                "sha256": hashlib.sha256(payload).hexdigest(),
                "size_bytes": len(payload),
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
