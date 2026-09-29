#!/usr/bin/env python3
"""Standalone verifier for the sanitized Campaign-A custody disclosure.

This verifier uses only the Python standard library and the public disclosure
authority embedded below.  It does not import the builder and does not read
the private lifecycle receipts, campaign directories, or outcome shards.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any


ENVELOPE_SCOPE = "sha256-of-canonical-ascii-json-of-record-field-v1"
DISCLOSURE_SCHEMA = (
    "waferqeq.experiment017-campaign-a-administrative-custody-disclosure"
)
DISCLOSURE_STATUS = (
    "sanitized-derived-disclosure-of-private-pre-freeze-administrative-history"
)
VERIFICATION_SCHEMA = (
    "waferqeq.experiment017-campaign-a-administrative-custody-disclosure-"
    "verification"
)
VERIFICATION_STATUS = "standalone-sanitized-disclosure-verified"
SENTINEL_ORDINALS = (0, 1, 78, 79, 146, 147, 204, 205)

MAX_JSON_BYTES = 32 * 1024
MAX_JSON_DEPTH = 32
MAX_JSON_NODES = 10_000
MAX_INTEGER_DIGITS = 32

_WINDOWS_DRIVE_PATH = re.compile(r"(?i)(?:^|[^a-z])[a-z]:[\\/]")
_EMAIL = re.compile(r"(?i)[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9.-]+")
_FORBIDDEN_OWNER_OR_PATH_FRAGMENTS = (
    "appdata",
    "documents/",
    "file://",
    "home/",
    "localhost",
    "python311",
    "userprofile",
    "users/",

)


class DisclosureVerificationError(ValueError):
    """Raised when a disclosure violates any frozen or privacy invariant."""


REDACTION_POINTERS = tuple(
    sorted(
        (
            *(
                {
                    "pointer": f"/record/runner_stdout/shards/{index}/path",
                    "replacement": f"repo:campaign-a-shard-{ordinal:04d}",
                    "source_role": "completion",
                }
                for index, ordinal in enumerate(SENTINEL_ORDINALS)
            ),
            {
                "pointer": "/record/campaign_root",
                "replacement": "repo:campaign-a-root",
                "source_role": "preflight",
            },
            {
                "pointer": "/record/runtime_identity/python_executable",
                "replacement": "runtime:python-executable",
                "source_role": "preflight",
            },
            {
                "pointer": "/record/runner_command/0",
                "replacement": "runtime:python-executable",
                "source_role": "start",
            },
            {
                "pointer": "/record/runner_command/2",
                "replacement": "repo:campaign-a-runner",
                "source_role": "start",
            },
            {
                "pointer": "/record/runner_command/5",
                "replacement": "repo:campaign-a-shards",
                "source_role": "start",
            },
        ),
        key=lambda item: (item["source_role"], item["pointer"]),
    )
)

RETAINED_SHARDS = (
    {
        "file_sha256": (
            "8fc676eadbbc4935b47be185cd1edd933142667a79281ac3e53a480b0bb3a947"
        ),
        "ordinal": 0,
        "outcome_status": "completed",
        "publication": "written",
        "record_sha256": (
            "d39b9c27f4bda29c51a1288a431f9683fad0b2e4800c2553f83851afc8f6ca0c"
        ),
    },
    {
        "file_sha256": (
            "82a458c1145aa36a584172f077ba841fa0a6724d0a303ca82ad3c5bd03e7edd7"
        ),
        "ordinal": 1,
        "outcome_status": "completed",
        "publication": "written",
        "record_sha256": (
            "34510e90d356ef998cbc45fd9ca1c95239d4b10b2628d66836494fd1abb3a198"
        ),
    },
    {
        "file_sha256": (
            "b6323c5451718c33a2abfe74c1922d57f366d601dbd2c6f5cef03d5f14939be5"
        ),
        "ordinal": 78,
        "outcome_status": "completed",
        "publication": "written",
        "record_sha256": (
            "bcc69d52994a47147c4ab5f536655b8f3c1b25d8828c87287c105b7ecba5fd44"
        ),
    },
    {
        "file_sha256": (
            "c6975cd5b592e3f214ad4eba568ef05dce399aa9b7acb6730ee1201c2ed6dab8"
        ),
        "ordinal": 79,
        "outcome_status": "completed",
        "publication": "written",
        "record_sha256": (
            "37294c876673af4ddd273afb594172bb2c5b156fc134880deedcc43ff402147e"
        ),
    },
    {
        "file_sha256": (
            "728498167684c4b18876d3128c0f39245b0b75bfd71e8a4807c6916d75b14f49"
        ),
        "ordinal": 146,
        "outcome_status": "completed",
        "publication": "written",
        "record_sha256": (
            "34e27a3d3c00021bd41cbeac6241f4cdabf39c4cdadece9fb845a513082697bd"
        ),
    },
    {
        "file_sha256": (
            "deeae63c73e81643f0166b062173d33e97d4a16716ffc909f66e8d63ac3a678d"
        ),
        "ordinal": 147,
        "outcome_status": "completed",
        "publication": "written",
        "record_sha256": (
            "c6b226c26fe1c76bd9ab1012db79bfcf7b261e983a8f2aa525a4e292119e7b47"
        ),
    },
    {
        "file_sha256": (
            "4404221804d5f24c1fb051681e02a017b330ad874dc674805dfdeb1f3ac2e0d9"
        ),
        "ordinal": 204,
        "outcome_status": "completed",
        "publication": "written",
        "record_sha256": (
            "b8eaaa37ac5603439143a369c76170deb330fb855c83cbd600f1dd56b8e4f50b"
        ),
    },
    {
        "file_sha256": (
            "98de55d7f44256f5ad067c7dd2f1009ae5738671b308afc16a1857a373d3eebc"
        ),
        "ordinal": 205,
        "outcome_status": "completed",
        "publication": "written",
        "record_sha256": (
            "216986c371afb3a7e47c4e2400c38be508880300635d94e0f01283c0af260148"
        ),
    },
)


def canonical_json_bytes(value: object) -> bytes:
    """Encode one value as canonical ASCII JSON, without a trailing LF."""

    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise DisclosureVerificationError(
            "value is not canonical JSON compatible"
        ) from error


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise DisclosureVerificationError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _bounded_integer(text: str) -> int:
    if len(text.lstrip("-")) > MAX_INTEGER_DIGITS:
        raise DisclosureVerificationError("JSON integer exceeds the digit limit")
    return int(text)


def _reject_float(_text: str) -> float:
    raise DisclosureVerificationError("JSON floats are forbidden")


def _reject_constant(_text: str) -> None:
    raise DisclosureVerificationError("non-finite JSON constants are forbidden")


def _shape(value: object, depth: int = 1) -> tuple[int, int]:
    if type(value) is dict:
        count = 1
        deepest = depth
        for key, item in value.items():
            if type(key) is not str:
                raise DisclosureVerificationError(
                    "JSON object key is not a string"
                )
            child_count, child_depth = _shape(item, depth + 1)
            count += child_count
            deepest = max(deepest, child_depth)
        return count, deepest
    if type(value) is list:
        count = 1
        deepest = depth
        for item in value:
            child_count, child_depth = _shape(item, depth + 1)
            count += child_count
            deepest = max(deepest, child_depth)
        return count, deepest
    if value is None or type(value) in {str, int, bool}:
        return 1, depth
    raise DisclosureVerificationError("unsupported JSON value type")


def _expected_record() -> dict[str, Any]:
    return {
        "claim_boundary": {
            "causal_evidence": False,
            "derived_disclosure_not_original_receipt": True,
            "external_preregistration": False,
            "matched_future_pair_eligible": False,
            "raw_receipts_private_and_not_publicly_reverified": True,
            "scientific_outcome_result": False,
            "self_hash_establishes_authenticity": False,
            "timing_evidence": False,
        },
        "concurrency_and_timing": {
            "administrative_timing_eligible": False,
            "concurrent_workload_observed": True,
            "sentinel_execution_claimed_uncontended": False,
            "wall_time_or_throughput_claim_allowed": False,
        },
        "historical_receipt_identities": [
            {
                "byte_count": 4511,
                "file_sha256": (
                    "80ab8ff32e6fce76ad7e431bbf523b15f974909d025cbe5200b187f3b19c6802"
                ),
                "record_sha256": (
                    "231fe2047dd9b0957ccf95c416ffdec344dcaffc552e3df5c21761ea08ccadb9"
                ),
                "role": "preflight",
                "schema": (
                    "waferqeq.experiment017-primary-sham-campaign-preflight"
                ),
                "status": "initialized-before-any-campaign-runner-launch",
            },
            {
                "byte_count": 2123,
                "file_sha256": (
                    "5ed0b8cdf3c9fdbd0399a02dd0fc635d6d3f12958360d11ea59b4f345c62970e"
                ),
                "record_sha256": (
                    "345ce60ae582404fe1ffec8766d7366950a278eb6d55057fa65ac49927def74b"
                ),
                "role": "start",
                "schema": "waferqeq.experiment017-primary-sham-campaign-start",
                "status": "runner-launch-authorized",
            },
            {
                "byte_count": 5762,
                "file_sha256": (
                    "006eaf01d531cd52180c034e8334eb3fffa75ae477bb3766386d9fa50c28f357"
                ),
                "record_sha256": (
                    "9dc49329b3262bb0d0dbf26c02807b826110bb3a787797c4b93fad3db18f933f"
                ),
                "role": "completion",
                "schema": (
                    "waferqeq.experiment017-primary-sham-campaign-completion"
                ),
                "status": "bounded-run-completed-and-validated",
            },
        ],
        "lifecycle_linkage": {
            "completion_start_record_sha256": (
                "345ce60ae582404fe1ffec8766d7366950a278eb6d55057fa65ac49927def74b"
            ),
            "sequence": 0,
            "start_preflight_record_sha256": (
                "231fe2047dd9b0957ccf95c416ffdec344dcaffc552e3df5c21761ea08ccadb9"
            ),
        },
        "prior_exposure": {
            "driver_source_sha256": (
                "34f0e6208c24666aeebbb48e6d04a37814ec91d454677f6ca14ae045e0f2ba7d"
            ),
            "known_prior_sham_enabled_cell_execution_count": 9,
            "known_prior_sham_enabled_unique_ordinal_count": 8,
            "known_prior_sham_enabled_unique_ordinals": list(SENTINEL_ORDINALS),
            "prior_unretained_diagnostic": {
                "execution_count": 1,
                "ordinal": 0,
                "shard_written": False,
            },
            "retained_shards": [dict(item) for item in RETAINED_SHARDS],
            "runner_source_sha256": (
                "d7440241b30198e99367690355510587b10918310db61963ccce7b63a663275d"
            ),
        },
        "redaction_manifest": {
            "method": "exact-json-pointer-value-projection-v1",
            "pointers": [dict(item) for item in REDACTION_POINTERS],
            "removed_value_hashes_retained": False,
        },
        "schema": DISCLOSURE_SCHEMA,
        "status": DISCLOSURE_STATUS,
        "version": 1,
    }


def _walk_strings(
    value: object,
    location: tuple[object, ...] = (),
) -> list[tuple[tuple[object, ...], str]]:
    found: list[tuple[tuple[object, ...], str]] = []
    if type(value) is dict:
        for key, item in value.items():
            found.extend(_walk_strings(item, (*location, key)))
    elif type(value) is list:
        for index, item in enumerate(value):
            found.extend(_walk_strings(item, (*location, index)))
    elif type(value) is str:
        found.append((location, value))
    return found


def _is_redaction_pointer_location(location: tuple[object, ...]) -> bool:
    return (
        len(location) == 5
        and location[0] == "record"
        and location[1] == "redaction_manifest"
        and location[2] == "pointers"
        and type(location[3]) is int
        and location[4] == "pointer"
    )


def _reject_owner_or_path_leakage(envelope: Mapping[str, Any]) -> None:
    expected_pointer_values = {
        item["pointer"] for item in REDACTION_POINTERS
    }
    expected_replacements = {
        item["replacement"] for item in REDACTION_POINTERS
    }
    for location, value in _walk_strings(envelope):
        if _is_redaction_pointer_location(location):
            if value not in expected_pointer_values:
                raise DisclosureVerificationError(
                    "unexpected JSON pointer in redaction manifest"
                )
            continue
        lower = value.lower()
        if (
            "\\" in value
            or _WINDOWS_DRIVE_PATH.search(value)
            or _EMAIL.search(value)
            or value.startswith(("/", "~/", "./", "../"))
            or "://" in value
            or any(fragment in lower for fragment in _FORBIDDEN_OWNER_OR_PATH_FRAGMENTS)
        ):
            raise DisclosureVerificationError(
                "owner identifier or host path leaked into disclosure"
            )
        if (value.startswith("repo:") or value.startswith("runtime:")) and (
            value not in expected_replacements
        ):
            raise DisclosureVerificationError(
                "unapproved portable replacement token"
            )


def _parse_disclosure(raw: bytes) -> dict[str, Any]:
    if not raw or len(raw) > MAX_JSON_BYTES:
        raise DisclosureVerificationError("disclosure violates the byte limit")
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
        raise DisclosureVerificationError(
            "disclosure is not single-LF terminated"
        )
    lowered = raw.lower()
    if (
        b"\\\\" in raw
        or b"file://" in lowered
        or b"appdata" in lowered

    ):
        raise DisclosureVerificationError(
            "encoded owner identifier or host path leaked into disclosure"
        )
    try:
        value = json.loads(
            raw[:-1].decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DisclosureVerificationError(
            "disclosure is not strict ASCII JSON"
        ) from error
    nodes, depth = _shape(value)
    if nodes > MAX_JSON_NODES or depth > MAX_JSON_DEPTH:
        raise DisclosureVerificationError(
            "disclosure violates the JSON shape limit"
        )
    if type(value) is not dict or canonical_json_bytes(value) + b"\n" != raw:
        raise DisclosureVerificationError(
            "disclosure is not canonical ASCII JSON"
        )
    return value


def _validate_envelope(envelope: Mapping[str, Any]) -> dict[str, Any]:
    if (
        type(envelope) is not dict
        or set(envelope) != {"record", "record_sha256", "record_sha256_scope"}
        or type(envelope.get("record")) is not dict
        or envelope.get("record_sha256_scope") != ENVELOPE_SCOPE
        or envelope.get("record_sha256")
        != sha256_record(envelope.get("record"))
    ):
        raise DisclosureVerificationError(
            "disclosure envelope or self-hash changed"
        )
    _reject_owner_or_path_leakage(envelope)
    expected = _expected_record()
    if envelope["record"] != expected:
        raise DisclosureVerificationError(
            "disclosure differs from the frozen safe projection"
        )
    pointers = envelope["record"]["redaction_manifest"]["pointers"]
    if (
        len(pointers) != 13
        or pointers != sorted(
            pointers,
            key=lambda item: (item["source_role"], item["pointer"]),
        )
    ):
        raise DisclosureVerificationError(
            "redaction pointer count or order changed"
        )
    return envelope["record"]


def _verification_report(
    envelope: Mapping[str, Any],
    *,
    disclosure_file_sha256: str,
) -> dict[str, Any]:
    body = {
        "checks": {
            "canonical_ascii_json_single_lf": True,
            "exact_frozen_projection": True,
            "exact_thirteen_redaction_pointers": True,
            "owner_or_host_path_leakage_absent": True,
            "private_receipts_or_shards_read_by_verifier": False,
        },
        "disclosure_file_sha256": disclosure_file_sha256,
        "disclosure_record_sha256": envelope["record_sha256"],
        "redaction_pointer_count": 13,
        "schema": VERIFICATION_SCHEMA,
        "status": VERIFICATION_STATUS,
        "version": 1,
    }
    return {
        "record": body,
        "record_sha256": sha256_record(body),
        "record_sha256_scope": ENVELOPE_SCOPE,
    }


def verify_disclosure_bytes(raw: bytes) -> dict[str, Any]:
    """Verify canonical disclosure bytes and return a safe report envelope."""

    if type(raw) is not bytes:
        raise DisclosureVerificationError("disclosure input must be bytes")
    envelope = _parse_disclosure(raw)
    _validate_envelope(envelope)
    return _verification_report(
        envelope,
        disclosure_file_sha256=sha256_bytes(raw),
    )


def verify_disclosure(path: Path) -> dict[str, Any]:
    """Verify one disclosure file without consulting any private source."""

    candidate = Path(path)
    if candidate.is_symlink() or not candidate.is_file():
        raise DisclosureVerificationError(
            "disclosure input is not a regular file"
        )
    raw = candidate.read_bytes()
    report = verify_disclosure_bytes(raw)
    if (
        candidate.is_symlink()
        or not candidate.is_file()
        or candidate.read_bytes() != raw
    ):
        raise DisclosureVerificationError(
            "disclosure changed during final reread"
        )
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "input",
        nargs="?",
        default="-",
        help="disclosure file, or '-' for stdin (default)",
    )
    arguments = parser.parse_args(argv)
    try:
        if arguments.input == "-":
            raw = sys.stdin.buffer.read(MAX_JSON_BYTES + 1)
            report = verify_disclosure_bytes(raw)
        else:
            report = verify_disclosure(Path(arguments.input))
        sys.stdout.buffer.write(canonical_json_bytes(report) + b"\n")
        sys.stdout.buffer.flush()
    except (OSError, DisclosureVerificationError) as error:
        raise SystemExit(
            f"custody disclosure verification failed: {error}"
        ) from error
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
