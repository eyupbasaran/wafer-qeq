#!/usr/bin/env python3
"""Audit or publish the verbatim-corrected attempt-004 authorization receipt."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import stat
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v1.json"
OUTPUT = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v2.json"
SOURCE_ID = (9_008, "5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc")
SOURCE_SEMANTIC_SHA256 = "46bef255751494f2943fd3a4a372e737479f6987827c3b1412272c255c1149b4"
OLD_MESSAGE = (
    "I acknowledge that attempt-003 consumed its sole transport authorization but failed before the wrapper at the Gate-E installed-inventory check. "
    "I authorize exactly one manual attempt-004, using one SSH connection and no automatic or within-attempt retry, to read-only verify and preserve attempts 001–003, "
    "package the same exact frozen dataset and Gate-E archive into a fresh attempt-004 remote namespace using an offline-validated transport-driver correction limited to that inventory check, "
    "and invoke the unchanged G16 Run002 wrapper at most once, only if all prelaunch checks pass, on the already authorized host. "
    "This authorizes no cleanup, scope expansion, additional science campaign, or physical WSE-3 execution."
)
OWNER_MESSAGE = (
    "I acknowledge that attempt-003 consumed its sole transport authorization but failed before the wrapper at the Gate-E installed-inventory check. "
    "I authorize exactly one manual attempt-004, using one SSH connection and no automatic or within-attempt retry, to read-only verify and preserve attempts 001–003, "
    "package the same exact frozen dataset and Gate-E archive into a fresh attempt-004 remote namespace using an offline-validated correction limited to that inventory check, "
    "and invoke the unchanged G16 Run002 wrapper at most once, only if all prelaunch checks pass, on the already authorized host. "
    "This authorizes no cleanup, scope expansion, additional science campaign, or physical WSE-3 execution.  "
)
OLD_MESSAGE_ID = (720, 722, "345a0003152514f53879c38b11e48dc044de6a890ed6aaeb938bd54be94631af")
OWNER_MESSAGE_ID = (705, 707, "0703a9b36e383c093e3de9738e6a3d8b8001463856f937494a343e2bc1095f36")


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT004_AUTHORIZATION_V2_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def semantic_digest(record: object) -> str:
    encoded = json.dumps(
        record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return digest(encoded)


def strict_json(payload: bytes, label: str) -> dict[str, object]:
    def hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate key: {key}")
            result[key] = value
        return result

    try:
        value = json.loads(payload, object_pairs_hook=hook)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        fail(f"{label} is not strict JSON: {exc}")
    if type(value) is not dict:
        fail(f"{label} is not an object")
    return value


def stable_read(path: Path, expected: tuple[int, str]) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    left = (
        before.st_dev, before.st_ino, before.st_mode, before.st_nlink,
        before.st_size, before.st_mtime_ns, before.st_ctime_ns,
    )
    right = (
        after.st_dev, after.st_ino, after.st_mode, after.st_nlink,
        after.st_size, after.st_mtime_ns, after.st_ctime_ns,
    )
    if left != right or (len(payload), digest(payload)) != expected:
        fail("source receipt identity differs")
    return payload


def build_record(source: dict[str, object]) -> dict[str, object]:
    record = copy.deepcopy(source)
    source_field = record.get("source")
    if source_field != {
        "kind": "explicit-repository-owner-instruction-after-attempt-003-review",
        "user_message": OLD_MESSAGE,
    }:
        fail("superseded receipt source quote differs")
    record["source"] = {
        "kind": "explicit-repository-owner-instruction-after-attempt-003-review",
        "user_message": OWNER_MESSAGE,
        "user_message_unicode_characters": OWNER_MESSAGE_ID[0],
        "user_message_utf8_bytes": OWNER_MESSAGE_ID[1],
        "user_message_sha256": OWNER_MESSAGE_ID[2],
        "user_message_terminal_newline": False,
        "user_message_trailing_ascii_spaces": 2,
        "capture_normalization": "none; preserves the two trailing ASCII spaces in the raw owner message",
    }
    record["supersedes"] = {
        "path": SOURCE.name,
        "bytes": SOURCE_ID[0],
        "sha256": SOURCE_ID[1],
        "semantic_sha256": SOURCE_SEMANTIC_SHA256,
        "launchable": False,
    }
    record["correction"] = {
        "kind": "verbatim-owner-message-transcription-correction-only",
        "corrected_utc": "2026-09-03T10:27:36Z",
        "authorized_scope_changed": False,
        "authorization_grant_changed": False,
        "new_transport_authority_granted": False,
        "new_wrapper_allowance_granted": False,
        "remote_action_performed_under_superseded_receipt": False,
        "old_user_message_unicode_characters": OLD_MESSAGE_ID[0],
        "old_user_message_utf8_bytes": OLD_MESSAGE_ID[1],
        "old_user_message_sha256": OLD_MESSAGE_ID[2],
        "removed_inserted_text": "transport-driver ",
        "restored_raw_trailing_ascii_spaces": 2,
        "corrected_user_message_unicode_characters": OWNER_MESSAGE_ID[0],
        "corrected_user_message_utf8_bytes": OWNER_MESSAGE_ID[1],
        "corrected_user_message_sha256": OWNER_MESSAGE_ID[2],
    }
    return record


def validate(source: dict[str, object], record: dict[str, object]) -> None:
    if semantic_digest(source) != SOURCE_SEMANTIC_SHA256:
        fail("superseded receipt semantic identity differs")
    if (len(OLD_MESSAGE), len(OLD_MESSAGE.encode("utf-8")), digest(OLD_MESSAGE.encode("utf-8"))) != OLD_MESSAGE_ID:
        fail("superseded quote constant identity differs")
    if (len(OWNER_MESSAGE), len(OWNER_MESSAGE.encode("utf-8")), digest(OWNER_MESSAGE.encode("utf-8"))) != OWNER_MESSAGE_ID:
        fail("owner quote constant identity differs")
    if not OWNER_MESSAGE.endswith("  ") or OWNER_MESSAGE.endswith("\n") or "transport-driver" in OWNER_MESSAGE:
        fail("owner quote boundary/content differs")
    expected = build_record(source)
    if record != expected:
        fail("corrected receipt differs from the exact transformation")
    if record.get("schema") != "waferqeq.m4-run002-manual-transport-retry-authorization.v1":
        fail("authorization schema differs")
    if record.get("version") != 1 or type(record.get("version")) is not int:
        fail("authorization version differs")
    if record.get("attempt") != 4 or type(record.get("attempt")) is not int:
        fail("authorization attempt differs")
    for key, expected_value in {
        "connection_attempts_exactly": 1,
        "wrapper_invocations_maximum": 1,
        "invoke_once_if_all_remote_prelaunch_checks_pass": True,
        "automatic_retry_authorized": False,
        "retry_within_attempt_authorized": False,
        "subsequent_manual_retry_authorized": False,
        "scope_expansion_authorized": False,
        "physical_wse3_execution_authorized": False,
        "automatic_cleanup_authorized": False,
        "attempt003_transport_authority_consumed_before_attempt": True,
        "unused_attempt003_wrapper_allowance_reusable": False,
        "attempt004_transport_authority_newly_authorized": True,
        "attempt004_wrapper_allowance_is_fresh_not_reused": True,
        "newly_authorized_science_campaigns": 0,
        "new_owner_instruction_required_after_any_failure": True,
    }.items():
        if record.get(key) != expected_value or type(record.get(key)) is not type(expected_value):
            fail(f"authorization boundary differs: {key}")
    old_without_changed = copy.deepcopy(source)
    new_without_changed = copy.deepcopy(record)
    old_without_changed.pop("source")
    new_without_changed.pop("source")
    new_without_changed.pop("supersedes")
    new_without_changed.pop("correction")
    if new_without_changed != old_without_changed:
        fail("a non-provenance authorization field changed")


def encode(record: dict[str, object]) -> bytes:
    payload = (json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    if b"\r" in payload or not payload.endswith(b"\n"):
        fail("receipt newline contract differs")
    if strict_json(payload, "encoded corrected receipt") != record:
        fail("corrected receipt round trip differs")
    return payload


def publish(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite output: {path}")
    with path.open("xb") as output:
        if output.write(payload) != len(payload):
            fail("short receipt write")
        output.flush()
        os.fsync(output.fileno())
    os.chmod(path, stat.S_IREAD)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Audit", "Build"), default="Audit")
    args = parser.parse_args()
    source_payload = stable_read(SOURCE, SOURCE_ID)
    source = strict_json(source_payload, "superseded attempt-004 authorization")
    record = build_record(source)
    validate(source, record)
    payload = encode(record)
    print(
        "RUN002_ATTEMPT004_AUTHORIZATION_V2_AUDIT_PASS "
        f"source={len(source_payload)}:{digest(source_payload)} "
        f"quote_chars={len(OWNER_MESSAGE)} quote_utf8={len(OWNER_MESSAGE.encode('utf-8'))}:"
        f"{digest(OWNER_MESSAGE.encode('utf-8'))} "
        f"receipt={len(payload)}:{digest(payload)} semantic={semantic_digest(record)} "
        "scope_changed=false authority_changed=false network_used=false"
    )
    if args.mode == "Build":
        publish(OUTPUT, payload)
        print("RUN002_ATTEMPT004_AUTHORIZATION_V2_PUBLISHED outputs=1 read_only=true")


if __name__ == "__main__":
    main()
