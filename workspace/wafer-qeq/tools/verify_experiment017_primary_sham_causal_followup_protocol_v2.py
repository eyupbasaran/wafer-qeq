#!/usr/bin/env python3
"""Independently verify the privacy-refrozen Experiment 017 protocol v2.

This verifier uses only the Python standard library.  It does not import the
protocol builder, the optimizer, the compiler package, or any producer
contract.  It reconstructs exact route bytes, fixed-tree digests, all three
cell orders, structural predictions, matched-context hashes, and claim
boundaries directly from the sealed JSON manifest.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "017_a2_critical_pair_development"
PROTOCOL_PATH = EXPERIMENT / "primary_sham_causal_followup_protocol_v2.json"
MANIFEST_PATH = (
    ROOT
    / "evidence"
    / "experiment017-primary-sham-portfolio-20260727"
    / "primary-sham-portfolio-manifest.json"
)
ANALYSIS_PATH = EXPERIMENT / "primary_sham_outcome_analysis_v1.json"
CUSTODY_PATH = EXPERIMENT / "primary_sham_outcome_analysis_custody_v1.json"
EXECUTION_POLICY_PATH = EXPERIMENT / "primary_sham_outcome_execution_policy_v1.json"
DEFAULT_RECEIPT_PATH = (
    EXPERIMENT / "primary_sham_causal_followup_protocol_verification_v2.json"
)
PROTOCOL_FILE_SHA256 = (
    "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
)
PROTOCOL_SHA256 = "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
RESTRICTED_PLAN_SHA256 = (
    "7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3"
)
COMPARATOR_PLAN_SHA256 = (
    "1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab"
)
MASKED_PLAN_SHA256 = "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
MANIFEST_FILE_SHA256 = (
    "e8efd824c232265e7f8db78a16da07615e8c768dba99a2eeaf00d79d3f787d29"
)
MANIFEST_SHA256 = "eab5c6a223ea0009a20137c4bbb2c88a8c129ed2d0181d84994b6cbffb460693"
ANALYSIS_SHA256 = "2ceff15691bc87220c3ad36b27add15706f2da8db8426ec21fc1d632730ef52b"
CUSTODY_SHA256 = "056775d176d84c6f6dc12cb12a54add1c284ac38b33eb58a63abfa63ca221fb2"
EXECUTION_POLICY_SHA256 = (
    "2b07a8dbb92dcb6a1ccd0e488a006dd16ac1866986bf4610daa1b4f822ddaba3"
)
CURRENT_PLAN_SHA256 = "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
PRODUCER_SOURCE_CLOSURE_SHA256 = (
    "ad68925a2f0c658bfd9eb41a99f168ae02bacaf36f5401f103ab7c490e59088a"
)
SENTINEL_PLAN_FILE_SHA256 = (
    "c8aaa400322e85efa12d465ad6898c3489954b01fe011395973685f3d5389bcc"
)
PRIOR_SENTINEL_ORDINALS = (0, 1, 78, 79, 146, 147, 204, 205)
DISCLOSURE_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/"
    "campaign_a_administrative_custody_disclosure_v1.json"
)
DISCLOSURE_FILE_SHA256 = (
    "a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e"
)
DISCLOSURE_RECORD_SHA256 = (
    "a2ffb33cecc1bee83629c34164f3753c537bec9c78488dcfd5dd42d57e861c86"
)
DISCLOSURE_SCHEMA = (
    "waferqeq.experiment017-campaign-a-administrative-custody-disclosure"
)
DISCLOSURE_STATUS = (
    "sanitized-derived-disclosure-of-private-pre-freeze-administrative-history"
)
PREDECESSOR_PROTOCOL_FILE_SHA256 = (
    "709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203"
)
PREDECESSOR_PROTOCOL_SHA256 = (
    "53056253217f70bc31e3141ab705bdaaafcac7ecefe96d549e3bf3458944b34e"
)
PROTOCOL_VERSION = 2
PLAN_VERSION = 1
STATE_ORDER = ("II", "S0I1", "I0A1", "S0A1")
MAIN_STATE_ORDER = ("II", "A0I1", "I0A1", "A0A1")
MASKED_CONDITION_ORDER = ("main-A0", "sham-S0")
MAX_JSON_BYTES = 32 * 1024 * 1024
MAX_DEPTH = 96
MAX_NODES = 4_000_000
MAX_INTEGER_DIGITS = 32
_SHA256 = re.compile(r"[0-9a-f]{64}")


REDACTION_POINTERS = tuple(
    sorted(
        (
            *(
                {
                    "pointer": f"/record/runner_stdout/shards/{index}/path",
                    "replacement": f"repo:campaign-a-shard-{ordinal:04d}",
                    "source_role": "completion",
                }
                for index, ordinal in enumerate(PRIOR_SENTINEL_ORDINALS)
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


class ProtocolVerificationError(ValueError):
    """Raised when any frozen protocol invariant fails."""


PROTOCOL_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_followup_protocol_v2.json"
)
MANIFEST_RELATIVE_PATH = PurePosixPath(
    "evidence/experiment017-primary-sham-portfolio-20260727/"
    "primary-sham-portfolio-manifest.json"
)
ANALYSIS_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/primary_sham_outcome_analysis_v1.json"
)
CUSTODY_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_outcome_analysis_custody_v1.json"
)
EXECUTION_POLICY_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_outcome_execution_policy_v1.json"
)
RECEIPT_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_followup_protocol_verification_v2.json"
)
ENVELOPE_SCOPE = "sha256-of-canonical-ascii-json-of-record-field-v1"


@dataclass(frozen=True)
class ProtocolVerificationLayout:
    """One repository root with fixed, nonredirectable relative inputs."""

    root: Path


def production_layout() -> ProtocolVerificationLayout:
    return ProtocolVerificationLayout(root=ROOT)


def _layout_root(layout: ProtocolVerificationLayout | None) -> Path:
    selected = production_layout() if layout is None else layout
    if type(selected) is not ProtocolVerificationLayout:
        raise ProtocolVerificationError("layout has the wrong type")
    root = Path(selected.root)
    if not root.is_absolute():
        raise ProtocolVerificationError("layout root must be absolute")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ProtocolVerificationError("layout root is not a directory")
    return root


def _fixed_path(root: Path, relative: PurePosixPath) -> Path:
    candidate = root.joinpath(*relative.parts)
    parent = candidate.parent.resolve(strict=True)
    if parent != root and root not in parent.parents:
        raise ProtocolVerificationError(
            "fixed verification path escapes the layout root"
        )
    return candidate


def canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise ProtocolVerificationError(
            "value is not canonical JSON compatible"
        ) from error


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _expected_disclosure_record() -> dict[str, Any]:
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
                "schema": ("waferqeq.experiment017-primary-sham-campaign-preflight"),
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
                "schema": ("waferqeq.experiment017-primary-sham-campaign-completion"),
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
            "known_prior_sham_enabled_unique_ordinals": list(PRIOR_SENTINEL_ORDINALS),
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


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ProtocolVerificationError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _bounded_integer(text: str) -> int:
    if len(text.lstrip("-")) > MAX_INTEGER_DIGITS:
        raise ProtocolVerificationError("JSON integer exceeds digit limit")
    return int(text)


def _reject_float(_text: str) -> float:
    raise ProtocolVerificationError("floating-point JSON is forbidden")


def _reject_constant(_text: str) -> object:
    raise ProtocolVerificationError("non-finite JSON is forbidden")


def _shape(value: object, depth: int = 1) -> tuple[int, int]:
    if type(value) is dict:
        count = 1
        deepest = depth
        for key, item in value.items():
            child_count, child_depth = _shape(item, depth + 1)
            count += 1 + child_count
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
    return 1, depth


def _load_canonical(
    path: Path,
    expected_sha256: str,
    *,
    require_canonical: bool,
) -> tuple[bytes, Any]:
    if path.is_symlink() or not path.is_file():
        raise ProtocolVerificationError(f"not a regular file: {path}")
    raw = path.read_bytes()
    if not raw or len(raw) > MAX_JSON_BYTES:
        raise ProtocolVerificationError(f"file violates byte limits: {path}")
    if sha256_bytes(raw) != expected_sha256:
        raise ProtocolVerificationError(f"file digest changed: {path}")
    payload = raw[:-1] if raw.endswith(b"\n") else raw
    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ProtocolVerificationError(f"invalid JSON: {path}") from error
    nodes, depth = _shape(value)
    if nodes > MAX_NODES or depth > MAX_DEPTH:
        raise ProtocolVerificationError(f"JSON shape limit failed: {path}")
    if require_canonical and (
        not raw.endswith(b"\n") or canonical_json_bytes(value) + b"\n" != raw
    ):
        raise ProtocolVerificationError(f"file is not canonical JSON: {path}")
    return raw, value


def _verify_sanitized_disclosure(
    path: Path,
) -> tuple[bytes, dict[str, Any]]:
    raw, envelope = _load_canonical(
        path,
        DISCLOSURE_FILE_SHA256,
        require_canonical=True,
    )
    if (
        len(raw) != 6012
        or type(envelope) is not dict
        or set(envelope) != {"record", "record_sha256", "record_sha256_scope"}
        or envelope.get("record_sha256") != DISCLOSURE_RECORD_SHA256
        or envelope.get("record_sha256_scope") != ENVELOPE_SCOPE
        or type(envelope.get("record")) is not dict
        or sha256_record(envelope["record"]) != DISCLOSURE_RECORD_SHA256
        or envelope["record"] != _expected_disclosure_record()
    ):
        raise ProtocolVerificationError(
            "sanitized disclosure differs from the full frozen safe projection"
        )
    record = envelope["record"]
    pointers = record["redaction_manifest"]["pointers"]
    if (
        len(pointers) != 13
        or pointers
        != sorted(
            pointers,
            key=lambda item: (item["source_role"], item["pointer"]),
        )
        or [item["ordinal"] for item in record["prior_exposure"]["retained_shards"]]
        != list(PRIOR_SENTINEL_ORDINALS)
    ):
        raise ProtocolVerificationError(
            "sanitized disclosure redaction or retained-shard projection changed"
        )
    return raw, record


def _pe(width: int, coordinate: tuple[int, int]) -> int:
    return coordinate[1] * width + coordinate[0]


def _walk(
    start: tuple[int, int],
    directions: Sequence[str],
) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    current = start
    result = []
    for direction in directions:
        delta = {"W": (-1, 0), "D": (0, -1)}[direction]
        following = (current[0] + delta[0], current[1] + delta[1])
        if min(following) < 0:
            raise ProtocolVerificationError("independent route leaves mesh")
        result.append((current, following))
        current = following
    if current != (0, 0):
        raise ProtocolVerificationError("independent route misses consumer")
    return result


def _tree(
    width: int,
    value_id: int,
    source: tuple[int, int],
    directions: Sequence[str],
) -> dict[str, Any]:
    root = _pe(width, source)
    return {
        "edges": sorted(
            [_pe(width, tail), _pe(width, head)]
            for tail, head in _walk(source, directions)
        ),
        "root_pe": root,
        "terminal_pes": sorted([0, root]),
        "value_id": value_id,
    }


def _trees(member: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    a = member["parameters"]["a"]
    b = member["parameters"]["b"]
    c = member["parameters"]["c"]
    width = a + b + 1
    r = 0 if a == 1 else max(1, a - c + 1)
    k = a - r
    result = {
        "I0": _tree(width, 0, (a, c), ["D"] * c + ["W"] * a),
        "I1": _tree(
            width,
            1,
            (a + b, c),
            ["D"] * c + ["W"] * (a + b),
        ),
        "S0": _tree(
            width,
            0,
            (a, c),
            ["W"] * r + ["D"] * (c - k) + ["W"] * k + ["D"] * k,
        ),
        "A0": _tree(width, 0, (a, c), ["W"] * a + ["D"] * c),
        "A1": _tree(
            width,
            1,
            (a + b, c),
            ["W"] * (a + b) + ["D"] * c,
        ),
    }
    if (
        result["S0"] != member.get("role0_A0", {}).get("tree")
        or result["A1"] != member.get("role1_A1", {}).get("tree")
        or sha256_record(result["S0"]) != sha256_record(member["role0_A0"]["tree"])
    ):
        raise ProtocolVerificationError(
            "independent route reconstruction differs from manifest"
        )
    return result


def _fixed_tree_sha256(
    workload_sha256: str,
    role0: Mapping[str, Any],
    role1: Mapping[str, Any],
) -> str:
    return sha256_record(
        {
            "schema": "waferqeq.fixed-multicast-trees",
            "trees": [dict(role0), dict(role1)],
            "version": 1,
            "workload_sha256": workload_sha256,
        }
    )


def _pair(
    trees: Mapping[str, Mapping[str, Any]],
    state: str,
    *,
    main: bool,
) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    if state == "II":
        return trees["I0"], trees["I1"]
    if state == "I0A1":
        return trees["I0"], trees["A1"]
    if state in {"S0I1", "A0I1"}:
        return trees["A0" if main else "S0"], trees["I1"]
    if state in {"S0A1", "A0A1"}:
        return trees["A0" if main else "S0"], trees["A1"]
    raise ProtocolVerificationError(f"unknown state: {state}")


def _prediction(
    a: int,
    b: int,
    c: int,
    payload_words: int,
    capacity_factor: int,
    state_index: int,
    *,
    main: bool,
) -> dict[str, Any]:
    total = 2 * a + b + 2 * c
    overlap = a if state_index == 0 else 0
    if state_index == 3:
        overlap = a + c if main else a
    return {
        "launched_batches": (total if capacity_factor == 1 else total - overlap),
        "maximum_directed_link_batches": (
            2 if capacity_factor == 1 and overlap > 0 else 1
        ),
        "occupied_epochs": a + b + c,
        "occupied_epochs_prediction_status": ("closed-form-fixed-route-prediction-R"),
        "payload_word_hops": payload_words * total,
        "transit_resident_words": payload_words * (total - 2),
    }


def _current_cells(
    manifest: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], str]:
    cells = []
    ordinal = 0
    for member_index, member in enumerate(manifest["member_records"]):
        for payload_index, payload in enumerate(member["payload_records"]):
            for capacity_index, resolution in enumerate(
                payload["initial_candidate_resolutions"]
            ):
                for arm_index, arm in enumerate(payload["optimizer_arms"]):
                    cell = {
                        "arm_id": arm["arm_id"],
                        "arm_index": arm_index,
                        "candidate_neighborhood_sha256": arm[
                            "candidate_neighborhood_sha256"
                        ],
                        "capacity_factor": resolution["capacity_factor"],
                        "capacity_id": resolution["capacity_id"],
                        "capacity_index": capacity_index,
                        "confirmatory_core_member": member["confirmatory_core_member"],
                        "development_scope_sha256": resolution["initial_fixed_ii"][
                            "development_scope_sha256"
                        ],
                        "initial_abstract_profile_sha256": resolution[
                            "initial_fixed_ii"
                        ]["abstract_profile_sha256"],
                        "initial_fixed_tree_sha256": resolution["initial_fixed_ii"][
                            "fixed_tree_sha256"
                        ],
                        "initial_schedule_sha256": resolution["initial_fixed_ii"][
                            "initial_schedule_sha256"
                        ],
                        "max_candidate_solves": arm["options"]["max_candidate_solves"],
                        "max_values_per_move": arm["options"]["max_values_per_move"],
                        "member_id": member["member_id"],
                        "member_index": member_index,
                        "ordinal": ordinal,
                        "parameters": dict(member["parameters"]),
                        "payload_index": payload_index,
                        "payload_words": payload["payload_words"],
                        "portfolio_sha256": payload["portfolio_sha256"],
                        "registry_ordinal": member["registry_ordinal"],
                        "resolution_sha256": resolution["resolution_sha256"],
                        "workload_sha256": payload["workload_sha256"],
                    }
                    cell["selected_context_sha256"] = sha256_record(
                        {
                            "arm": arm,
                            "member": member,
                            "payload": payload,
                            "resolution": resolution,
                        }
                    )
                    cell["plan_cell_sha256"] = sha256_record(cell)
                    cells.append(cell)
                    ordinal += 1
    body = {
        "analysis_custody_file_sha256": CUSTODY_SHA256,
        "analysis_plan_file_sha256": ANALYSIS_SHA256,
        "cell_count": 560,
        "cells": cells,
        "execution_policy_file_sha256": EXECUTION_POLICY_SHA256,
        "formal_cost_ceiling": {
            "certifier_fixed_tree_replay_ceiling": 179200,
            "combined_optimizer_and_certifier_ceiling": 358400,
            "initial_fixed_tree_reconstruction_unique_context_count": 280,
            "optimizer_fixed_tree_solve_ceiling": 179200,
            "per_shard_initial_fixed_tree_reconstruction_ceiling": 560,
            "total_per_shard_execution_ceiling": 358960,
        },
        "manifest_file_sha256": MANIFEST_FILE_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "ordering": (
            "member_records-then-payload_records-then-"
            "initial_candidate_resolutions-then-optimizer_arms-v1"
        ),
        "schema": "waferqeq.experiment017-primary-sham-outcome-plan",
        "sentinel_ordinals": [0, 1, 78, 79, 146, 147, 204, 205],
        "sentinel_plan_file_sha256": SENTINEL_PLAN_FILE_SHA256,
        "version": 1,
    }
    digest = sha256_record(body)
    if len(cells) != 560 or digest != CURRENT_PLAN_SHA256:
        raise ProtocolVerificationError("current 560 plan did not reproduce")
    return cells, digest


def _expected_restricted_cell(
    *,
    ordinal: int,
    member_index: int,
    member: Mapping[str, Any],
    payload_index: int,
    payload: Mapping[str, Any],
    capacity_index: int,
    resolution: Mapping[str, Any],
    state_index: int,
    state: str,
    main_state: str,
    trees: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    a = member["parameters"]["a"]
    b = member["parameters"]["b"]
    c = member["parameters"]["c"]
    sham_fixed = _fixed_tree_sha256(
        payload["workload_sha256"],
        *_pair(trees, state, main=False),
    )
    main_fixed = _fixed_tree_sha256(
        payload["workload_sha256"],
        *_pair(trees, main_state, main=True),
    )
    if state == "II" and (
        sham_fixed != resolution["initial_fixed_ii"]["fixed_tree_sha256"]
    ):
        raise ProtocolVerificationError("II fixed-tree digest changed")
    cell = {
        "capacity_factor": resolution["capacity_factor"],
        "capacity_id": resolution["capacity_id"],
        "capacity_index": capacity_index,
        "confirmatory_core_member": member["confirmatory_core_member"],
        "geometry_record_sha256": member["geometry_record_sha256"],
        "legacy_alias_exact_negative_control_expected": (
            member["expected_resolution_class"] == "legacy-alias"
        ),
        "main_benchmark_fixed_tree_sha256": main_fixed,
        "main_benchmark_state": main_state,
        "member_id": member["member_id"],
        "member_index": member_index,
        "ordinal": ordinal,
        "parameters": dict(member["parameters"]),
        "payload_index": payload_index,
        "payload_words": payload["payload_words"],
        "production_resolution_stratum": member["expected_resolution_class"],
        "registry_ordinal": member["registry_ordinal"],
        "sham_fixed_tree_sha256": sham_fixed,
        "sham_state": state,
        "sham_state_factor": {
            "role0_uses_S0": state_index in {1, 3},
            "role1_uses_A1": state_index in {2, 3},
        },
        "state_index": state_index,
        "structural_main_prediction": _prediction(
            a,
            b,
            c,
            payload["payload_words"],
            resolution["capacity_factor"],
            state_index,
            main=True,
        ),
        "structural_sham_prediction": _prediction(
            a,
            b,
            c,
            payload["payload_words"],
            resolution["capacity_factor"],
            state_index,
            main=False,
        ),
        "workload_sha256": payload["workload_sha256"],
    }
    cell["cell_sha256"] = sha256_record(cell)
    return cell


def _verify_restricted(
    plan: Mapping[str, Any],
    manifest: Mapping[str, Any],
) -> dict[str, int]:
    cells = plan.get("cells")
    if (
        type(cells) is not list
        or plan.get("cell_count") != 1120
        or plan.get("state_order") != list(STATE_ORDER)
        or plan.get("schema")
        != "waferqeq.experiment017-primary-sham-restricted-four-state-plan"
    ):
        raise ProtocolVerificationError("restricted plan header changed")
    ordinal = 0
    interaction_checks = 0
    for member_index, member in enumerate(manifest["member_records"]):
        trees = _trees(member)
        for payload_index, payload in enumerate(member["payload_records"]):
            for capacity_index, resolution in enumerate(
                payload["initial_candidate_resolutions"]
            ):
                quartet = []
                for state_index, (state, main_state) in enumerate(
                    zip(STATE_ORDER, MAIN_STATE_ORDER, strict=True)
                ):
                    expected = _expected_restricted_cell(
                        ordinal=ordinal,
                        member_index=member_index,
                        member=member,
                        payload_index=payload_index,
                        payload=payload,
                        capacity_index=capacity_index,
                        resolution=resolution,
                        state_index=state_index,
                        state=state,
                        main_state=main_state,
                        trees=trees,
                    )
                    if cells[ordinal] != expected:
                        raise ProtocolVerificationError(
                            f"restricted cell changed at ordinal {ordinal}"
                        )
                    quartet.append(expected)
                    ordinal += 1
                sham_batches = [
                    item["structural_sham_prediction"]["launched_batches"]
                    for item in quartet
                ]
                main_batches = [
                    item["structural_main_prediction"]["launched_batches"]
                    for item in quartet
                ]
                sham_interaction = (
                    sham_batches[3]
                    + sham_batches[0]
                    - sham_batches[1]
                    - sham_batches[2]
                )
                main_interaction = (
                    main_batches[3]
                    + main_batches[0]
                    - main_batches[1]
                    - main_batches[2]
                )
                a = member["parameters"]["a"]
                c = member["parameters"]["c"]
                factor = resolution["capacity_factor"]
                expected_sham = 0 if factor == 1 else -2 * a
                expected_main = 0 if factor == 1 else -(2 * a + c)
                if (
                    sham_interaction != expected_sham
                    or main_interaction != expected_main
                    or main_interaction - sham_interaction != (0 if factor == 1 else -c)
                ):
                    raise ProtocolVerificationError(
                        "independent interaction prediction failed"
                    )
                interaction_checks += 1
    body = dict(plan)
    digest = body.pop("plan_sha256", None)
    if (
        ordinal != 1120
        or digest != RESTRICTED_PLAN_SHA256
        or sha256_record(body) != RESTRICTED_PLAN_SHA256
    ):
        raise ProtocolVerificationError("restricted plan digest changed")
    return {"cell_count": ordinal, "quartet_count": interaction_checks}


def _expected_comparator_cell(
    *,
    ordinal: int,
    member_index: int,
    member: Mapping[str, Any],
    payload_index: int,
    payload: Mapping[str, Any],
    capacity_index: int,
    resolution: Mapping[str, Any],
    arm_index: int,
    arm: Mapping[str, Any],
    matched: Mapping[str, Any],
) -> dict[str, Any]:
    context = {
        "arm_id": arm["arm_id"],
        "candidate_policy": (
            "complete-current-legacy-neighborhood-with-zero-explicit-portfolio-entries"
        ),
        "capacity_factor": resolution["capacity_factor"],
        "development_scope_sha256": resolution["initial_fixed_ii"][
            "development_scope_sha256"
        ],
        "fixed_tree_solver_options": arm["options"]["fixed_tree_exhaustive"],
        "initial_abstract_profile_sha256": resolution["initial_fixed_ii"][
            "abstract_profile_sha256"
        ],
        "initial_fixed_tree_sha256": resolution["initial_fixed_ii"][
            "fixed_tree_sha256"
        ],
        "initial_schedule_sha256": resolution["initial_fixed_ii"][
            "initial_schedule_sha256"
        ],
        "legacy_candidate_neighborhood_sha256": arm["candidate_neighborhood"][
            "legacy_candidate_neighborhood_sha256"
        ],
        "max_candidate_solves": arm["options"]["max_candidate_solves"],
        "max_descent_steps": arm["options"]["max_descent_steps"],
        "max_values_per_move": arm["options"]["max_values_per_move"],
        "member_id": member["member_id"],
        "payload_words": payload["payload_words"],
        "workload_sha256": payload["workload_sha256"],
    }
    cell = {
        "arm_id": arm["arm_id"],
        "arm_index": arm_index,
        "capacity_factor": resolution["capacity_factor"],
        "capacity_id": resolution["capacity_id"],
        "capacity_index": capacity_index,
        "confirmatory_core_member": member["confirmatory_core_member"],
        "legacy_alias_exact_negative_control_expected": (
            member["expected_resolution_class"] == "legacy-alias"
        ),
        "legacy_main_context": context,
        "legacy_main_context_sha256": sha256_record(context),
        "matched_sham_enabled_candidate_neighborhood_sha256": arm[
            "candidate_neighborhood_sha256"
        ],
        "matched_sham_enabled_ordinal": ordinal,
        "matched_sham_enabled_plan_cell_sha256": matched["plan_cell_sha256"],
        "matched_sham_enabled_selected_context_sha256": matched[
            "selected_context_sha256"
        ],
        "member_id": member["member_id"],
        "member_index": member_index,
        "ordinal": ordinal,
        "parameters": dict(member["parameters"]),
        "payload_index": payload_index,
        "payload_words": payload["payload_words"],
        "prior_unretained_diagnostic_execution": ordinal == 0,
        "prior_retained_sham_enabled_sentinel_shard": (
            ordinal in PRIOR_SENTINEL_ORDINALS
        ),
        "production_resolution_stratum": member["expected_resolution_class"],
        "registry_ordinal": member["registry_ordinal"],
    }
    cell["cell_sha256"] = sha256_record(cell)
    return cell


def _verify_comparator(
    plan: Mapping[str, Any],
    manifest: Mapping[str, Any],
    current_cells: Sequence[Mapping[str, Any]],
) -> dict[str, int]:
    cells = plan.get("cells")
    if (
        type(cells) is not list
        or len(cells) != 560
        or plan.get("matched_sham_enabled_plan_sha256") != CURRENT_PLAN_SHA256
        or plan.get("prior_exposure_flag_scope")
        != (
            "flags describe only the matched current sham-enabled plan cell; "
            "no new legacy-only comparator outcome existed before this freeze"
        )
    ):
        raise ProtocolVerificationError("comparator plan header changed")
    ordinal = 0
    for member_index, member in enumerate(manifest["member_records"]):
        for payload_index, payload in enumerate(member["payload_records"]):
            for capacity_index, resolution in enumerate(
                payload["initial_candidate_resolutions"]
            ):
                for arm_index, arm in enumerate(payload["optimizer_arms"]):
                    expected = _expected_comparator_cell(
                        ordinal=ordinal,
                        member_index=member_index,
                        member=member,
                        payload_index=payload_index,
                        payload=payload,
                        capacity_index=capacity_index,
                        resolution=resolution,
                        arm_index=arm_index,
                        arm=arm,
                        matched=current_cells[ordinal],
                    )
                    if cells[ordinal] != expected:
                        raise ProtocolVerificationError(
                            f"comparator cell changed at ordinal {ordinal}"
                        )
                    ordinal += 1
    body = dict(plan)
    digest = body.pop("plan_sha256", None)
    aliases = Counter(
        item["legacy_alias_exact_negative_control_expected"] for item in cells
    )
    unretained = Counter(
        item["prior_unretained_diagnostic_execution"] for item in cells
    )
    retained = Counter(
        item["prior_retained_sham_enabled_sentinel_shard"] for item in cells
    )
    if (
        digest != COMPARATOR_PLAN_SHA256
        or sha256_record(body) != COMPARATOR_PLAN_SHA256
        or aliases != {False: 400, True: 160}
        or unretained != {False: 559, True: 1}
        or retained != {False: 552, True: 8}
    ):
        raise ProtocolVerificationError(
            "comparator digest, alias null, or prior exposure changed"
        )
    return {
        "alias_negative_control_cell_count": aliases[True],
        "cell_count": ordinal,
        "prior_retained_sentinel_cell_count": retained[True],
        "prior_unretained_diagnostic_cell_count": unretained[True],
    }


def _expected_masked_cell(
    *,
    ordinal: int,
    member_index: int,
    member: Mapping[str, Any],
    payload_index: int,
    payload: Mapping[str, Any],
    capacity_index: int,
    resolution: Mapping[str, Any],
    arm_index: int,
    arm: Mapping[str, Any],
    condition_index: int,
    condition: str,
    trees: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    role0_name = "A0" if condition == "main-A0" else "S0"
    role0 = trees[role0_name]
    context = {
        "arm_id": arm["arm_id"],
        "candidate_order": [
            "incumbent-II-repack",
            f"role0-{role0_name}",
            "role1-A1",
            (
                f"role0-{role0_name}-plus-role1-A1"
                if arm["arm_id"] == "A2"
                else "joint-move-disabled"
            ),
        ],
        "capacity_factor": resolution["capacity_factor"],
        "development_scope_sha256": resolution["initial_fixed_ii"][
            "development_scope_sha256"
        ],
        "fixed_tree_solver_options": arm["options"]["fixed_tree_exhaustive"],
        "initial_abstract_profile_sha256": resolution["initial_fixed_ii"][
            "abstract_profile_sha256"
        ],
        "initial_fixed_tree_sha256": resolution["initial_fixed_ii"][
            "fixed_tree_sha256"
        ],
        "initial_schedule_sha256": resolution["initial_fixed_ii"][
            "initial_schedule_sha256"
        ],
        "masked_condition": condition,
        "max_candidate_solves": arm["options"]["max_candidate_solves"],
        "max_descent_steps": arm["options"]["max_descent_steps"],
        "max_values_per_move": arm["options"]["max_values_per_move"],
        "member_id": member["member_id"],
        "role0_candidate_tree": role0,
        "role0_candidate_tree_sha256": sha256_record(role0),
        "role1_common_A1_tree": trees["A1"],
        "role1_common_A1_tree_sha256": sha256_record(trees["A1"]),
        "workload_sha256": payload["workload_sha256"],
    }
    cell = {
        "arm_id": arm["arm_id"],
        "arm_index": arm_index,
        "capacity_factor": resolution["capacity_factor"],
        "capacity_id": resolution["capacity_id"],
        "capacity_index": capacity_index,
        "condition_index": condition_index,
        "confirmatory_core_member": member["confirmatory_core_member"],
        "masked_condition": condition,
        "masked_context": context,
        "masked_context_sha256": sha256_record(context),
        "member_id": member["member_id"],
        "member_index": member_index,
        "ordinal": ordinal,
        "parameters": dict(member["parameters"]),
        "payload_index": payload_index,
        "payload_words": payload["payload_words"],
        "production_resolution_stratum": member["expected_resolution_class"],
        "registry_ordinal": member["registry_ordinal"],
    }
    cell["cell_sha256"] = sha256_record(cell)
    return cell


def _verify_masked(
    plan: Mapping[str, Any],
    manifest: Mapping[str, Any],
) -> dict[str, int]:
    cells = plan.get("cells")
    if (
        type(cells) is not list
        or len(cells) != 1120
        or plan.get("condition_order") != list(MASKED_CONDITION_ORDER)
        or plan.get("schema")
        != "waferqeq.experiment017-primary-sham-masked-route-intervention-plan"
    ):
        raise ProtocolVerificationError("masked plan header changed")
    ordinal = 0
    pair_count = 0
    for member_index, member in enumerate(manifest["member_records"]):
        trees = _trees(member)
        for payload_index, payload in enumerate(member["payload_records"]):
            for capacity_index, resolution in enumerate(
                payload["initial_candidate_resolutions"]
            ):
                for arm_index, arm in enumerate(payload["optimizer_arms"]):
                    pair = []
                    for condition_index, condition in enumerate(MASKED_CONDITION_ORDER):
                        expected = _expected_masked_cell(
                            ordinal=ordinal,
                            member_index=member_index,
                            member=member,
                            payload_index=payload_index,
                            payload=payload,
                            capacity_index=capacity_index,
                            resolution=resolution,
                            arm_index=arm_index,
                            arm=arm,
                            condition_index=condition_index,
                            condition=condition,
                            trees=trees,
                        )
                        if cells[ordinal] != expected:
                            raise ProtocolVerificationError(
                                f"masked cell changed at ordinal {ordinal}"
                            )
                        pair.append(expected)
                        ordinal += 1
                    main_context = dict(pair[0]["masked_context"])
                    sham_context = dict(pair[1]["masked_context"])
                    for context in (main_context, sham_context):
                        context.pop("candidate_order")
                        context.pop("masked_condition")
                        context.pop("role0_candidate_tree")
                        context.pop("role0_candidate_tree_sha256")
                    if main_context != sham_context:
                        raise ProtocolVerificationError(
                            "masked pair differs outside role0 intervention"
                        )
                    pair_count += 1
    body = dict(plan)
    digest = body.pop("plan_sha256", None)
    if (
        digest != MASKED_PLAN_SHA256
        or sha256_record(body) != MASKED_PLAN_SHA256
        or ordinal != 1120
        or pair_count != 560
    ):
        raise ProtocolVerificationError("masked plan digest changed")
    return {"cell_count": ordinal, "matched_pair_count": pair_count}


def _verify_campaign_custody(
    protocol: Mapping[str, Any],
    disclosure_record: Mapping[str, Any],
) -> dict[str, Any]:
    ordinals = list(PRIOR_SENTINEL_ORDINALS)
    amendment = protocol.get("amendment")
    expected_amendment = {
        "predecessor_protocol_file_sha256": (PREDECESSOR_PROTOCOL_FILE_SHA256),
        "predecessor_protocol_sha256": PREDECESSOR_PROTOCOL_SHA256,
        "predecessor_raw_bytes_required_for_v2_verification": False,
        "scope": "custody-privacy-only-no-scientific-design-change",
        "scientific_commitments_changed": False,
        "scientific_plan_hashes": {
            "current_sham_enabled": CURRENT_PLAN_SHA256,
            "legacy_main_optimizer_comparator": COMPARATOR_PLAN_SHA256,
            "masked_main_vs_sham_optimizer_intervention": MASKED_PLAN_SHA256,
            "restricted_four_state_sham": RESTRICTED_PLAN_SHA256,
        },
    }
    expected_campaign = {
        "custody_source": "sanitized-derived-disclosure-v1",
        "disclosure_file_byte_count": 6012,
        "disclosure_file_sha256": DISCLOSURE_FILE_SHA256,
        "disclosure_path": DISCLOSURE_RELATIVE_PATH.as_posix(),
        "disclosure_record_sha256": DISCLOSURE_RECORD_SHA256,
        "disclosure_schema": DISCLOSURE_SCHEMA,
        "disclosure_status": DISCLOSURE_STATUS,
        "disclosure_version": 1,
        "raw_lifecycle_receipts_read_by_v2_builder": False,
        "raw_outcome_shards_read_by_v2_builder": False,
        "redaction_pointer_count": 13,
    }
    expected_provenance = {
        "evidence_class": (
            "inherited-operator-declaration-from-v1-protocol-not-proven-by-"
            "disclosure-or-lifecycle-receipts"
        ),
        "predecessor_protocol_file_sha256": PREDECESSOR_PROTOCOL_FILE_SHA256,
        "predecessor_protocol_sha256": PREDECESSOR_PROTOCOL_SHA256,
    }
    custody = protocol.get("custody_disclosure", {})
    if (
        amendment != expected_amendment
        or custody.get("known_prior_sham_enabled_cell_execution_count") != 9
        or custody.get("known_prior_sham_enabled_unique_ordinal_count") != 8
        or custody.get("known_prior_sham_enabled_unique_ordinals") != ordinals
        or custody.get("prior_unretained_diagnostic")
        != {"execution_count": 1, "ordinal": 0, "shard_written": False}
        or custody.get("prior_retained_campaign_a") != expected_campaign
        or custody.get("legacy_only_comparator_outcome_count_before_freeze") != 0
        or custody.get("legacy_only_comparator_outcomes_observed_before_freeze")
        is not False
        or custody.get("masked_main_vs_sham_outcome_count_before_freeze") != 0
        or custody.get("masked_main_vs_sham_outcomes_observed_before_freeze")
        is not False
        or custody.get("restricted_sham_fixed_state_outcome_count_before_freeze") != 0
        or custody.get("restricted_sham_fixed_state_outcomes_observed_before_freeze")
        is not False
        or custody.get("scientific_outcome_values_inspected_before_protocol_freeze")
        is not False
        or custody.get(
            "scientific_outcome_values_inspected_before_protocol_freeze_provenance"
        )
        != expected_provenance
        or custody.get("strict_external_preregistration_claim_allowed") is not False
        or disclosure_record != _expected_disclosure_record()
    ):
        raise ProtocolVerificationError(
            "privacy-refrozen Campaign-A custody disclosure changed"
        )
    retained = disclosure_record["prior_exposure"]["retained_shards"]
    return {
        "administrative_timing_eligible": False,
        "disclosure_file_sha256": DISCLOSURE_FILE_SHA256,
        "disclosure_record_sha256": DISCLOSURE_RECORD_SHA256,
        "prior_retained_shard_count": len(retained),
        "prior_sham_enabled_execution_count": 9,
        "prior_sham_enabled_unique_ordinal_count": 8,
        "raw_lifecycle_receipt_read_count": 0,
        "raw_outcome_shard_read_count": 0,
        "redaction_pointer_count": 13,
        "scientific_outcome_inspection_declaration_evidence_class": (
            expected_provenance["evidence_class"]
        ),
        "scientific_outcome_values_inspected_before_protocol_freeze": False,
        "sentinel_execution_claimed_uncontended": False,
    }


def _verify_policy(protocol: Mapping[str, Any]) -> None:
    identification = protocol.get("identification", {})
    augmentation = identification.get("legacy_main_optimizer_comparator", {})
    masked = identification.get(
        "masked_main_vs_sham_optimizer_intervention",
        {},
    )
    claims = protocol.get("claim_gates", {})
    predictions = protocol.get("predictions_and_estimands", {})
    custody = protocol.get("custody_disclosure", {})
    failure = protocol.get("failure_and_cap_policy", {})
    nonclaims = protocol.get("nonclaims", {})
    report = protocol.get("reporting", {})
    strata = protocol.get("strata", {})
    if (
        protocol.get("schema")
        != "waferqeq.experiment017-primary-sham-causal-followup-protocol"
        or protocol.get("version") != PROTOCOL_VERSION
        or (
            "candidate-set augmentation"
            not in augmentation.get("identified_intervention", "")
            and "append the exact"
            not in augmentation.get(
                "identified_intervention",
                "",
            )
        )
        or "pure main-route versus sham-route replacement"
        not in augmentation.get("not_identified", [])
        or masked.get("required_for_any_production_optimizer_main_vs_sham_claim")
        is not True
        or "required"
        not in claims.get(
            "G9_production_main_vs_sham_optimizer_claim",
            "",
        )
        or predictions.get("at_capacity_2p", {}).get("sham_interaction") != "-2a"
        or predictions.get("at_capacity_2p", {}).get("main_interaction") != "-(2a+c)"
        or predictions.get("at_capacity_2p", {}).get("main_minus_sham_interaction")
        != "-c"
        or predictions.get("masked_optimizer_predictions", {}).get(
            "capacity_modulated_main_minus_sham_escape_contrast"
        )
        != "-c"
        or predictions.get("legacy_optimizer_comparator_directional_prediction")
        is not None
        or custody.get("known_prior_sham_enabled_cell_execution_count") != 9
        or custody.get("masked_main_vs_sham_outcomes_observed_before_freeze")
        is not False
        or failure.get("candidate_solve_cap_is_local_optimum") is not False
        or failure.get("success_filtering_allowed") is not False
        or failure.get("partial_quartet_or_pair_inference_allowed") is not False
        or nonclaims.get("current_560_is_pure_sham_only") is not False
        or nonclaims.get("current_560_is_a_causal_main_vs_sham_comparison") is not False
        or nonclaims.get("protocol_self_hash_establishes_authenticity") is not False
        or report.get("restricted_masked_and_augmentation_estimands_may_be_pooled")
        is not False
        or report.get("prior_campaign_a_administrative_timing_excluded") is not True
        or report.get("prior_campaign_a_not_described_as_uncontended") is not True
        or strata.get("exact_denominators")
        != {
            "admitted_parent_count": 70,
            "confirmatory_core_parent_count": 24,
            "legacy_only_new_cell_count": 560,
            "masked_main_vs_sham_cell_count": 1120,
            "matched_existing_sham_enabled_cell_count": 560,
            "restricted_fixed_state_cell_count": 1120,
        }
    ):
        raise ProtocolVerificationError(
            "identification, prediction, failure, or claim policy changed"
        )


def verify_protocol(
    layout: ProtocolVerificationLayout | None = None,
) -> dict[str, Any]:
    root = _layout_root(layout)
    protocol_raw, envelope = _load_canonical(
        _fixed_path(root, PROTOCOL_RELATIVE_PATH),
        PROTOCOL_FILE_SHA256,
        require_canonical=True,
    )
    _manifest_raw, manifest_envelope = _load_canonical(
        _fixed_path(root, MANIFEST_RELATIVE_PATH),
        MANIFEST_FILE_SHA256,
        require_canonical=True,
    )
    _load_canonical(
        _fixed_path(root, ANALYSIS_RELATIVE_PATH),
        ANALYSIS_SHA256,
        require_canonical=False,
    )
    _load_canonical(
        _fixed_path(root, CUSTODY_RELATIVE_PATH),
        CUSTODY_SHA256,
        require_canonical=False,
    )
    _load_canonical(
        _fixed_path(root, EXECUTION_POLICY_RELATIVE_PATH),
        EXECUTION_POLICY_SHA256,
        require_canonical=False,
    )
    _disclosure_raw, disclosure_record = _verify_sanitized_disclosure(
        _fixed_path(root, DISCLOSURE_RELATIVE_PATH)
    )
    if (
        type(envelope) is not dict
        or set(envelope) != {"protocol", "protocol_sha256", "protocol_sha256_scope"}
        or envelope.get("protocol_sha256") != PROTOCOL_SHA256
        or envelope.get("protocol_sha256_scope")
        != "sha256-of-canonical-ascii-json-of-protocol-field-v1"
        or sha256_record(envelope.get("protocol")) != PROTOCOL_SHA256
        or manifest_envelope.get("manifest_sha256") != MANIFEST_SHA256
        or sha256_record(manifest_envelope.get("manifest")) != MANIFEST_SHA256
    ):
        raise ProtocolVerificationError("protocol or manifest envelope changed")
    protocol = envelope["protocol"]
    manifest = manifest_envelope["manifest"]
    bindings = protocol.get("bindings", {})
    if (
        bindings.get("manifest_file_sha256") != MANIFEST_FILE_SHA256
        or bindings.get("manifest_sha256") != MANIFEST_SHA256
        or bindings.get("analysis_file_sha256") != ANALYSIS_SHA256
        or bindings.get("analysis_custody_file_sha256") != CUSTODY_SHA256
        or bindings.get("execution_policy_file_sha256") != EXECUTION_POLICY_SHA256
        or bindings.get("campaign_a_administrative_custody_disclosure_file_sha256")
        != DISCLOSURE_FILE_SHA256
        or bindings.get("campaign_a_administrative_custody_disclosure_record_sha256")
        != DISCLOSURE_RECORD_SHA256
        or bindings.get("current_sham_enabled_plan_sha256") != CURRENT_PLAN_SHA256
        or bindings.get("producer_semantic_source_closure_sha256")
        != PRODUCER_SOURCE_CLOSURE_SHA256
    ):
        raise ProtocolVerificationError("protocol frozen bindings changed")
    if (
        len(manifest.get("member_records", [])) != 70
        or manifest.get("summary", {}).get("admitted_core_parent_count") != 24
        or manifest.get("summary", {}).get("excluded_c1_parent_count") != 42
    ):
        raise ProtocolVerificationError("manifest population changed")
    current_cells, current_digest = _current_cells(manifest)
    designs = protocol.get("designs", {})
    restricted = _verify_restricted(
        designs.get("restricted_four_state_sham", {}),
        manifest,
    )
    comparator = _verify_comparator(
        designs.get("legacy_main_optimizer_comparator", {}),
        manifest,
        current_cells,
    )
    masked = _verify_masked(
        designs.get("masked_main_vs_sham_optimizer_intervention", {}),
        manifest,
    )
    _verify_policy(protocol)
    campaign_custody = _verify_campaign_custody(
        protocol,
        disclosure_record,
    )
    body = {
        "campaign_a_custody": campaign_custody,
        "checks": {
            "campaign_a_raw_lifecycle_receipts_read": False,
            "campaign_a_raw_outcome_shards_read": False,
            "campaign_a_sanitized_disclosure_independently_verified": True,
            "campaign_a_wall_time_excluded": True,
            "canonical_protocol_bytes": True,
            "current_560_plan_independently_reconstructed": True,
            "masked_pairs_differ_only_by_exact_A0_or_S0": True,
            "no_optimizer_or_solver_executed": True,
            "policy_distinguishes_mechanism_masked_and_augmentation": True,
            "restricted_interactions_independently_recomputed": True,
            "sealed_manifest_independently_parsed": True,
        },
        "comparator": comparator,
        "comparator_plan_sha256": COMPARATOR_PLAN_SHA256,
        "current_sham_enabled_plan_sha256": current_digest,
        "manifest_sha256": MANIFEST_SHA256,
        "masked": masked,
        "masked_plan_sha256": MASKED_PLAN_SHA256,
        "nonclaims": {
            "authenticity_established_by_self_hash": False,
            "fabric_or_wse3_execution_verified": False,
            "optimizer_outcomes_observed_by_verifier": False,
            "prior_campaign_a_execution_uncontended": False,
            "prior_campaign_a_timing_eligible": False,
            "prior_campaign_a_raw_receipts_publicly_reverified": False,
            "protocol_is_external_preregistration": False,
        },
        "protocol_file_sha256": sha256_bytes(protocol_raw),
        "protocol_sha256": PROTOCOL_SHA256,
        "restricted": restricted,
        "restricted_plan_sha256": RESTRICTED_PLAN_SHA256,
        "schema": ("waferqeq.experiment017-primary-sham-causal-followup-verification"),
        "status": (
            "independently-verified-privacy-refrozen-outcome-free-three-part-"
            "protocol-v2"
        ),
        "version": PROTOCOL_VERSION,
    }
    return {
        "record": body,
        "record_sha256": sha256_record(body),
        "record_sha256_scope": ("sha256-of-canonical-ascii-json-of-record-field-v1"),
    }


def build_verification_candidate_bytes(
    layout: ProtocolVerificationLayout | None = None,
) -> bytes:
    return canonical_json_bytes(verify_protocol(layout)) + b"\n"


def retain_verification_candidate(
    layout: ProtocolVerificationLayout | None = None,
) -> bytes:
    root = _layout_root(layout)
    path = _fixed_path(root, RECEIPT_RELATIVE_PATH)
    data = build_verification_candidate_bytes(layout)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise ProtocolVerificationError("verification output already exists")
    descriptor, name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
    )
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return data


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--retain",
        action="store_true",
        help="exclusively retain the fixed production v2 verification receipt",
    )
    arguments = parser.parse_args(argv)
    try:
        output = (
            retain_verification_candidate()
            if arguments.retain
            else build_verification_candidate_bytes()
        )
    except (OSError, ProtocolVerificationError) as error:
        raise SystemExit(f"causal follow-up protocol v2 verification failed: {error}")
    sys.stdout.buffer.write(output)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
