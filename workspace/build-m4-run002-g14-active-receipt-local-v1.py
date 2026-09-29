#!/usr/bin/env python3
"""Deterministically render the G14 Run002 active repair receipt to stdout."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import stat
import sys
from pathlib import Path
from types import ModuleType


ROOT = Path(__file__).resolve().parent
REPO = ROOT / "wafer-qeq-m4"
TEMPLATE = (
    REPO
    / "tests/fixtures/m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json"
)
Q7 = (
    REPO
    / "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json"
)
GATE = REPO / "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"

GOVERNANCE_COMMIT = "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"
QUALIFICATION_COMMIT = "a18a3485c14223382222d5ec99113ce6c3ba4ae4"
FREEZE_DATE_UTC = "2026-09-03"
Q7_RELATIVE = "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json"

EXPECTED_INPUTS = {
    TEMPLATE: (
        9_511,
        "2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec",
    ),
    Q7: (
        31_640,
        "ded182fff426f03cbd32cb2a0dffcb0b4c75c452f8955450be062e3834dd124c",
    ),
    GATE: (
        128_557,
        "553d4df909422c6b9099f0ab3121e8e39a09ee3095a2171ac69966a900dcc3e8",
    ),
}


def fail(message: str) -> None:
    raise SystemExit(f"M4_RUN002_G14_ACTIVE_RECEIPT_ERROR: {message}")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_read(path: Path) -> bytes:
    expected_bytes, expected_sha = EXPECTED_INPUTS[path]
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        fail(f"input is not a regular non-symlink: {path}")
    if before.st_nlink != 1:
        fail(f"input link count differs: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    before_identity = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    )
    after_identity = (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_nlink,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
    )
    if before_identity != after_identity:
        fail(f"input changed while read: {path}")
    if len(payload) != expected_bytes or sha256(payload) != expected_sha:
        fail(f"input identity differs: {path}")
    return payload


def reject_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            fail(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def strict_json(payload: bytes, label: str) -> dict[str, object]:
    try:
        parsed = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=reject_duplicates,
            parse_constant=lambda token: fail(f"nonfinite JSON token in {label}: {token}"),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"{label} is not strict ASCII JSON: {exc}")
    if type(parsed) is not dict:
        fail(f"{label} root is not an object")
    canonical = json.dumps(parsed, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"
    if payload != canonical:
        fail(f"{label} is not canonical")
    return parsed


def load_gate() -> ModuleType:
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("_m4_run002_g14_gate", GATE)
    if spec is None or spec.loader is None:
        fail("could not load activation gate")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def render() -> bytes:
    template_payload = stable_read(TEMPLATE)
    q7_payload = stable_read(Q7)
    stable_read(GATE)
    template = strict_json(template_payload, "inactive receipt template")
    q7 = strict_json(q7_payload, "Q7 qualification")
    if (
        q7.get("status") != "compiler-free-run002-preactivation-passed"
        or q7.get("source", {}).get("governance_commit") != GOVERNANCE_COMMIT
        or q7.get("qualification", {}).get("qualification_namespace")
        != {"attempt": 12, "series": "q7"}
    ):
        fail("Q7 semantic identity differs")

    gate = load_gate()
    if gate.PREACTIVATION_RELATIVE != Q7_RELATIVE:
        fail("activation gate Q7 path differs")
    record = copy.deepcopy(template)
    record.update(
        {
            "status": gate.ACTIVE_STATUS,
            "freeze_date_utc": FREEZE_DATE_UTC,
            "authority": copy.deepcopy(gate.ACTIVE_AUTHORITY),
            "owner_approval": copy.deepcopy(gate.EXPECTED_OWNER_APPROVAL),
            "execution_scope": copy.deepcopy(gate.ACTIVE_EXECUTION_SCOPE),
            "claim_boundary": gate.ACTIVE_REPAIR_CLAIM_BOUNDARY,
        }
    )
    bindings = record.get("bindings")
    if type(bindings) is not dict:
        fail("inactive template bindings are malformed")
    bindings.update(
        {
            "preactivation_qualification": {
                "path": Q7_RELATIVE,
                "bytes": len(q7_payload),
                "sha256": sha256(q7_payload),
            },
            "governance_commit": GOVERNANCE_COMMIT,
            "qualification_custody_commit": QUALIFICATION_COMMIT,
            "activation_parent_commit": QUALIFICATION_COMMIT,
        }
    )
    validated_bindings = gate._validate_receipt(record)
    if validated_bindings != bindings:
        fail("activation gate receipt validation returned different bindings")
    rendered = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"
    if strict_json(rendered, "active receipt") != record:
        fail("active receipt round-trip differs")
    return rendered


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Audit", "Render"), default="Audit")
    args = parser.parse_args()
    payload = render()
    if args.mode == "Audit":
        print(
            "M4_RUN002_G14_ACTIVE_RECEIPT_AUDIT_PASS "
            f"bytes={len(payload)} sha256={sha256(payload)} "
            f"governance={GOVERNANCE_COMMIT} qualification={QUALIFICATION_COMMIT}"
        )
        return
    sys.stdout.buffer.write(payload)
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
