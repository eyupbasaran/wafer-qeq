#!/usr/bin/env python3
"""Build the sanitized Experiment 017 Campaign-A custody disclosure.

The production builder reads exactly three frozen lifecycle receipts.  It
never opens, enumerates, hashes, or otherwise inspects an outcome shard.  The
default operation emits candidate bytes to stdout; retained publication is an
explicit, exclusive-create operation and never overwrites an existing file.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

PREFLIGHT_RELATIVE_PATH = PurePosixPath(
    "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1/"
    "lifecycle/preflight.json"
)
START_RELATIVE_PATH = PurePosixPath(
    "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1/"
    "lifecycle/invocation-000000-start.json"
)
COMPLETION_RELATIVE_PATH = PurePosixPath(
    "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1/"
    "lifecycle/invocation-000000-completion.json"
)
DISCLOSURE_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/"
    "campaign_a_administrative_custody_disclosure_v1.json"
)

ENVELOPE_SCOPE = "sha256-of-canonical-ascii-json-of-record-field-v1"
DISCLOSURE_SCHEMA = (
    "waferqeq.experiment017-campaign-a-administrative-custody-disclosure"
)
DISCLOSURE_STATUS = (
    "sanitized-derived-disclosure-of-private-pre-freeze-administrative-history"
)
SENTINEL_ORDINALS = (0, 1, 78, 79, 146, 147, 204, 205)

MAX_JSON_BYTES = 16 * 1024
MAX_JSON_DEPTH = 32
MAX_JSON_NODES = 10_000
MAX_INTEGER_DIGITS = 32


class DisclosureBuildError(ValueError):
    """Raised when the fixed source or disclosure contract is not satisfied."""


@dataclass(frozen=True)
class DisclosureSourceLayout:
    """A root plus four fixed repo-relative custody paths.

    Tests may redirect ``root`` to an isolated copy.  The four relative paths
    are authority constants and cannot be redirected.
    """

    root: Path
    preflight_relative_path: PurePosixPath = PREFLIGHT_RELATIVE_PATH
    start_relative_path: PurePosixPath = START_RELATIVE_PATH
    completion_relative_path: PurePosixPath = COMPLETION_RELATIVE_PATH
    disclosure_relative_path: PurePosixPath = DISCLOSURE_RELATIVE_PATH


@dataclass(frozen=True)
class _SourceAuthority:
    role: str
    relative_path: PurePosixPath
    byte_count: int
    file_sha256: str
    record_sha256: str
    schema: str
    status: str


@dataclass(frozen=True)
class _LoadedSource:
    authority: _SourceAuthority
    path: Path
    raw: bytes
    envelope: dict[str, Any]


SOURCE_AUTHORITIES = (
    _SourceAuthority(
        role="preflight",
        relative_path=PREFLIGHT_RELATIVE_PATH,
        byte_count=4511,
        file_sha256=(
            "80ab8ff32e6fce76ad7e431bbf523b15f974909d025cbe5200b187f3b19c6802"
        ),
        record_sha256=(
            "231fe2047dd9b0957ccf95c416ffdec344dcaffc552e3df5c21761ea08ccadb9"
        ),
        schema="waferqeq.experiment017-primary-sham-campaign-preflight",
        status="initialized-before-any-campaign-runner-launch",
    ),
    _SourceAuthority(
        role="start",
        relative_path=START_RELATIVE_PATH,
        byte_count=2123,
        file_sha256=(
            "5ed0b8cdf3c9fdbd0399a02dd0fc635d6d3f12958360d11ea59b4f345c62970e"
        ),
        record_sha256=(
            "345ce60ae582404fe1ffec8766d7366950a278eb6d55057fa65ac49927def74b"
        ),
        schema="waferqeq.experiment017-primary-sham-campaign-start",
        status="runner-launch-authorized",
    ),
    _SourceAuthority(
        role="completion",
        relative_path=COMPLETION_RELATIVE_PATH,
        byte_count=5762,
        file_sha256=(
            "006eaf01d531cd52180c034e8334eb3fffa75ae477bb3766386d9fa50c28f357"
        ),
        record_sha256=(
            "9dc49329b3262bb0d0dbf26c02807b826110bb3a787797c4b93fad3db18f933f"
        ),
        schema="waferqeq.experiment017-primary-sham-campaign-completion",
        status="bounded-run-completed-and-validated",
    ),
)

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


def production_layout() -> DisclosureSourceLayout:
    """Return the fixed production layout."""

    return DisclosureSourceLayout(root=ROOT)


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
        raise DisclosureBuildError(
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
            raise DisclosureBuildError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _bounded_integer(text: str) -> int:
    if len(text.lstrip("-")) > MAX_INTEGER_DIGITS:
        raise DisclosureBuildError("JSON integer exceeds the digit limit")
    return int(text)


def _reject_float(_text: str) -> float:
    raise DisclosureBuildError("JSON floats are forbidden")


def _reject_constant(_text: str) -> None:
    raise DisclosureBuildError("non-finite JSON constants are forbidden")


def _shape(value: object, depth: int = 1) -> tuple[int, int]:
    if type(value) is dict:
        count = 1
        deepest = depth
        for key, item in value.items():
            if type(key) is not str:
                raise DisclosureBuildError("JSON object key is not a string")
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
    raise DisclosureBuildError("unsupported JSON value type")


def _parse_canonical_envelope(raw: bytes, *, label: str) -> dict[str, Any]:
    if not raw or len(raw) > MAX_JSON_BYTES:
        raise DisclosureBuildError(f"{label} violates the JSON byte limit")
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
        raise DisclosureBuildError(f"{label} is not single-LF terminated")
    try:
        value = json.loads(
            raw[:-1].decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DisclosureBuildError(f"{label} is not strict ASCII JSON") from error
    nodes, depth = _shape(value)
    if nodes > MAX_JSON_NODES or depth > MAX_JSON_DEPTH:
        raise DisclosureBuildError(f"{label} violates the JSON shape limit")
    if type(value) is not dict or canonical_json_bytes(value) + b"\n" != raw:
        raise DisclosureBuildError(f"{label} is not canonical ASCII JSON")
    if set(value) != {"record", "record_sha256", "record_sha256_scope"}:
        raise DisclosureBuildError(f"{label} envelope keys changed")
    if (
        type(value.get("record")) is not dict
        or value.get("record_sha256_scope") != ENVELOPE_SCOPE
        or value.get("record_sha256") != sha256_record(value["record"])
    ):
        raise DisclosureBuildError(f"{label} envelope self-hash changed")
    return value


def _validate_layout(
    layout: DisclosureSourceLayout | None,
) -> tuple[DisclosureSourceLayout, Path]:
    chosen = production_layout() if layout is None else layout
    if type(chosen) is not DisclosureSourceLayout:
        raise DisclosureBuildError("layout has the wrong type")
    expected = {
        "preflight_relative_path": PREFLIGHT_RELATIVE_PATH,
        "start_relative_path": START_RELATIVE_PATH,
        "completion_relative_path": COMPLETION_RELATIVE_PATH,
        "disclosure_relative_path": DISCLOSURE_RELATIVE_PATH,
    }
    for field, authority in expected.items():
        value = getattr(chosen, field)
        if type(value) is not PurePosixPath or value != authority:
            raise DisclosureBuildError(
                f"{field} redirects a fixed production-relative path"
            )
        if value.is_absolute() or ".." in value.parts:
            raise DisclosureBuildError(f"{field} is not a safe relative path")
    root = Path(chosen.root)
    if not root.is_absolute():
        raise DisclosureBuildError("layout root must be absolute")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise DisclosureBuildError("layout root is not a directory")
    return chosen, root


def _path_under(root: Path, relative: PurePosixPath) -> Path:
    candidate = root.joinpath(*relative.parts)
    resolved_parent = candidate.parent.resolve(strict=True)
    if resolved_parent != root and root not in resolved_parent.parents:
        raise DisclosureBuildError("fixed path escapes the layout root")
    return candidate


def _load_source(root: Path, authority: _SourceAuthority) -> _LoadedSource:
    path = _path_under(root, authority.relative_path)
    if path.is_symlink() or not path.is_file():
        raise DisclosureBuildError(f"{authority.role} is not a regular file")
    raw = path.read_bytes()
    if len(raw) != authority.byte_count:
        raise DisclosureBuildError(f"{authority.role} byte count changed")
    if sha256_bytes(raw) != authority.file_sha256:
        raise DisclosureBuildError(f"{authority.role} file digest changed")
    envelope = _parse_canonical_envelope(raw, label=authority.role)
    record = envelope["record"]
    if (
        envelope["record_sha256"] != authority.record_sha256
        or record.get("schema") != authority.schema
        or record.get("status") != authority.status
        or record.get("version") != 1
    ):
        raise DisclosureBuildError(f"{authority.role} authority changed")
    return _LoadedSource(authority, path, raw, envelope)


def _record(source: _LoadedSource) -> dict[str, Any]:
    return source.envelope["record"]


def _require_exact_redaction_targets(
    preflight: Mapping[str, Any],
    start: Mapping[str, Any],
    completion: Mapping[str, Any],
) -> None:
    runner_command = start.get("runner_command")
    stdout_shards = completion.get("runner_stdout", {}).get("shards")
    if (
        type(preflight.get("campaign_root")) is not str
        or type(preflight.get("runtime_identity")) is not dict
        or type(preflight["runtime_identity"].get("python_executable")) is not str
        or type(runner_command) is not list
        or len(runner_command) != 7
        or any(type(runner_command[index]) is not str for index in (0, 2, 5))
        or type(stdout_shards) is not list
        or len(stdout_shards) != len(SENTINEL_ORDINALS)
        or any(
            type(item) is not dict or type(item.get("path")) is not str
            for item in stdout_shards
        )
    ):
        raise DisclosureBuildError("the exact 13 redaction targets changed")
    if len(REDACTION_POINTERS) != 13 or REDACTION_POINTERS != tuple(
        sorted(
            REDACTION_POINTERS,
            key=lambda item: (item["source_role"], item["pointer"]),
        )
    ):
        raise DisclosureBuildError("redaction pointer authority changed")


def _validate_lifecycle_linkage(
    sources: Mapping[str, _LoadedSource],
) -> None:
    preflight = _record(sources["preflight"])
    start = _record(sources["start"])
    completion = _record(sources["completion"])
    ordinals = list(SENTINEL_ORDINALS)

    preflight_bindings = preflight.get("bindings")
    start_bindings = start.get("context_bindings")
    shard_records = completion.get("shard_records")
    runner_stdout = completion.get("runner_stdout")
    stdout_shards = (
        runner_stdout.get("shards") if type(runner_stdout) is dict else None
    )
    if (
        type(preflight_bindings) is not dict
        or start_bindings != preflight_bindings
        or preflight.get("allowed_execution", {}).get("sentinel_ordinals")
        != ordinals
        or preflight.get("runner_dry_plan", {}).get("sentinel_ordinals")
        != ordinals
        or preflight.get("runner_dry_plan", {}).get("cell_count") != 560
        or start.get("selected_ordinals") != ordinals
        or start.get("selection_mode") != "sentinel"
        or start.get("sequence") != 0
        or start.get("preflight_record_sha256")
        != sources["preflight"].authority.record_sha256
        or start.get("driver_source_sha256")
        != preflight_bindings.get("driver_source_sha256")
        or completion.get("selected_ordinals") != ordinals
        or completion.get("sequence") != 0
        or completion.get("start_record_sha256")
        != sources["start"].authority.record_sha256
        or completion.get("driver_source_sha256")
        != preflight_bindings.get("driver_source_sha256")
        or completion.get("runner_exit_code") != 0
        or type(shard_records) is not list
        or len(shard_records) != len(ordinals)
        or type(stdout_shards) is not list
        or len(stdout_shards) != len(ordinals)
    ):
        raise DisclosureBuildError("Campaign-A lifecycle linkage changed")

    preexisting = start.get("preexisting_selected_shards")
    if (
        type(preexisting) is not list
        or len(preexisting) != len(ordinals)
        or [
            {
                "file_sha256": None,
                "ordinal": ordinal,
                "record_sha256": None,
            }
            for ordinal in ordinals
        ]
        != preexisting
    ):
        raise DisclosureBuildError("preexisting-shard custody changed")

    for index, ordinal in enumerate(ordinals):
        retained = shard_records[index]
        stdout_item = stdout_shards[index]
        if (
            type(retained) is not dict
            or set(retained)
            != {
                "file_sha256",
                "ordinal",
                "outcome_status",
                "publication",
                "record_sha256",
            }
            or retained.get("ordinal") != ordinal
            or retained.get("outcome_status") != "completed"
            or retained.get("publication") != "written"
            or type(stdout_item) is not dict
            or stdout_item.get("ordinal") != ordinal
            or stdout_item.get("outcome_status") != retained["outcome_status"]
            or stdout_item.get("publication") != retained["publication"]
            or stdout_item.get("record_sha256") != retained["record_sha256"]
        ):
            raise DisclosureBuildError("retained-shard linkage changed")

    if (
        completion.get("runner_stdout_sha256")
        != sha256_record(runner_stdout)
        or runner_stdout.get("status") != "completed-bounded-run"
        or runner_stdout.get("administrative_timing_is_not_scientific_performance")
        is not True
    ):
        raise DisclosureBuildError("completion stdout custody changed")
    _require_exact_redaction_targets(preflight, start, completion)


def _project_disclosure_record(
    sources: Mapping[str, _LoadedSource],
) -> dict[str, Any]:
    preflight = _record(sources["preflight"])
    start = _record(sources["start"])
    completion = _record(sources["completion"])
    bindings = preflight["bindings"]

    identities = [
        {
            "byte_count": source.authority.byte_count,
            "file_sha256": source.authority.file_sha256,
            "record_sha256": source.authority.record_sha256,
            "role": source.authority.role,
            "schema": source.envelope["record"]["schema"],
            "status": source.envelope["record"]["status"],
        }
        for source in (sources["preflight"], sources["start"], sources["completion"])
    ]
    retained_shards = [
        {
            "file_sha256": item["file_sha256"],
            "ordinal": item["ordinal"],
            "outcome_status": item["outcome_status"],
            "publication": item["publication"],
            "record_sha256": item["record_sha256"],
        }
        for item in completion["shard_records"]
    ]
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
        "historical_receipt_identities": identities,
        "lifecycle_linkage": {
            "completion_start_record_sha256": completion["start_record_sha256"],
            "sequence": start["sequence"],
            "start_preflight_record_sha256": start["preflight_record_sha256"],
        },
        "prior_exposure": {
            "driver_source_sha256": bindings["driver_source_sha256"],
            "known_prior_sham_enabled_cell_execution_count": 9,
            "known_prior_sham_enabled_unique_ordinal_count": 8,
            "known_prior_sham_enabled_unique_ordinals": list(SENTINEL_ORDINALS),
            "prior_unretained_diagnostic": {
                "execution_count": 1,
                "ordinal": 0,
                "shard_written": False,
            },
            "retained_shards": retained_shards,
            "runner_source_sha256": bindings["runner_source_sha256"],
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


def _final_reread_sources(sources: Mapping[str, _LoadedSource]) -> None:
    for role in ("preflight", "start", "completion"):
        source = sources[role]
        if (
            source.path.is_symlink()
            or not source.path.is_file()
            or source.path.read_bytes() != source.raw
        ):
            raise DisclosureBuildError(
                f"{role} changed during disclosure construction"
            )


def build_disclosure_candidate(
    layout: DisclosureSourceLayout | None = None,
) -> dict[str, Any]:
    """Build and return the self-hashed disclosure envelope in memory."""

    _chosen, root = _validate_layout(layout)
    loaded = {
        authority.role: _load_source(root, authority)
        for authority in SOURCE_AUTHORITIES
    }
    _validate_lifecycle_linkage(loaded)
    record = _project_disclosure_record(loaded)
    if set(record) != {
        "claim_boundary",
        "concurrency_and_timing",
        "historical_receipt_identities",
        "lifecycle_linkage",
        "prior_exposure",
        "redaction_manifest",
        "schema",
        "status",
        "version",
    }:
        raise DisclosureBuildError("disclosure record keys changed")
    envelope = {
        "record": record,
        "record_sha256": sha256_record(record),
        "record_sha256_scope": ENVELOPE_SCOPE,
    }
    raw = canonical_json_bytes(envelope) + b"\n"
    _parse_canonical_envelope(raw, label="disclosure candidate")
    _final_reread_sources(loaded)
    return envelope


def build_disclosure_candidate_bytes(
    layout: DisclosureSourceLayout | None = None,
) -> bytes:
    """Build canonical ASCII+LF candidate bytes without retaining them."""

    envelope = build_disclosure_candidate(layout)
    return canonical_json_bytes(envelope) + b"\n"


def _exclusive_publish(path: Path, raw: bytes) -> None:
    if path.exists() or path.is_symlink():
        raise DisclosureBuildError("retained disclosure already exists")
    if not path.parent.is_dir():
        raise DisclosureBuildError("retained disclosure parent is absent")
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".candidate",
        dir=path.parent,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if temporary.read_bytes() != raw:
            raise DisclosureBuildError("candidate temporary reread changed")
        try:
            os.link(temporary, path)
        except FileExistsError as error:
            raise DisclosureBuildError(
                "retained disclosure already exists"
            ) from error
        if path.is_symlink() or not path.is_file() or path.read_bytes() != raw:
            raise DisclosureBuildError("retained disclosure final reread changed")
    finally:
        temporary.unlink(missing_ok=True)


def retain_disclosure_candidate(
    layout: DisclosureSourceLayout | None = None,
) -> bytes:
    """Exclusively retain the fixed candidate and return its exact bytes."""

    chosen, root = _validate_layout(layout)
    raw = build_disclosure_candidate_bytes(chosen)
    path = _path_under(root, chosen.disclosure_relative_path)
    _exclusive_publish(path, raw)
    return raw


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--emit-candidate",
        action="store_true",
        help="emit candidate bytes to stdout without retaining them (default)",
    )
    mode.add_argument(
        "--retain",
        action="store_true",
        help="exclusively retain the fixed production disclosure",
    )
    arguments = parser.parse_args(argv)
    try:
        raw = (
            retain_disclosure_candidate()
            if arguments.retain
            else build_disclosure_candidate_bytes()
        )
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()
    except (OSError, DisclosureBuildError) as error:
        raise SystemExit(f"custody disclosure build failed: {error}") from error
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
