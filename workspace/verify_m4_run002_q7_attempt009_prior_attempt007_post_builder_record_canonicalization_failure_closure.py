#!/usr/bin/env python3
"""Verify the exact source-and-transcript Q7 attempt-009 failure closure."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import stat
import sys
import zlib
from pathlib import Path
from typing import Any, NoReturn

CLOSURE_NAME = (
    "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
    "canonicalization_failure_closure_v1.json"
)
EXPECTED_BYTES = 14_874
EXPECTED_SHA256 = "2724b03783661267ccf90df556cc88a2457c8fa3cc44df8db968f80996f04975"
EXPECTED_SCHEMA = (
    "waferqeq.m4-run002-q7-attempt009-prior-attempt007-post-builder-record-"
    "canonicalization-failure-closure.v1"
)
EXPECTED_STATUS = (
    "consumed-terminal-compiler-free-q7-historical-record-canonicalization-failure"
)
RESULT_STATUS = (
    "verified-consumed-terminal-compiler-free-q7-historical-record-"
    "canonicalization-failure"
)
_EXPECTED_ZLIB_BASE64 = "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"


class VerificationError(RuntimeError):
    """The closure or a bound source identity is invalid."""


def fail(message: str) -> NoReturn:
    raise VerificationError(message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: Any) -> bytes:
    try:
        rendered = json.dumps(
            value,
            sort_keys=True,
            indent=2,
            ensure_ascii=True,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise VerificationError("record cannot be canonically rendered") from exc
    return rendered.encode("ascii") + b"\n"


def _duplicate_free_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            fail(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_float(value: str) -> NoReturn:
    fail(f"JSON floating-point value is forbidden: {value}")


def _reject_constant(value: str) -> NoReturn:
    fail(f"non-finite JSON constant is forbidden: {value}")


def strict_json(data: bytes, label: str) -> dict[str, Any]:
    if not data or b"\x00" in data or b"\r" in data:
        fail(f"{label} is empty, NUL-bearing, or CR-bearing")
    try:
        text = data.decode("ascii", errors="strict")
        parsed = json.loads(
            text,
            object_pairs_hook=_duplicate_free_object,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise VerificationError(f"{label} is not strict ASCII JSON") from exc
    if type(parsed) is not dict:
        fail(f"{label} is not a JSON object")
    if canonical(parsed) != data:
        fail(f"{label} is not exact sorted indented canonical JSON plus LF")
    return parsed


def typed_equal(left: Any, right: Any) -> bool:
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        return list(left) == list(right) and all(
            typed_equal(left[key], right[key]) for key in left
        )
    if type(left) is list:
        return len(left) == len(right) and all(
            typed_equal(a, b) for a, b in zip(left, right, strict=True)
        )
    return bool(left == right)


try:
    EXPECTED_CANONICAL_BYTES = zlib.decompress(base64.b64decode(_EXPECTED_ZLIB_BASE64))
except (ValueError, zlib.error) as exc:  # pragma: no cover - frozen-source defect
    raise RuntimeError("embedded closure bytes cannot be decoded") from exc
if (
    len(EXPECTED_CANONICAL_BYTES) != EXPECTED_BYTES
    or sha256(EXPECTED_CANONICAL_BYTES) != EXPECTED_SHA256
):  # pragma: no cover - frozen-source defect
    raise RuntimeError("embedded closure identity differs")
EXPECTED_RECORD = strict_json(EXPECTED_CANONICAL_BYTES, "embedded expected closure")


def _decode_stream(record: dict[str, Any], label: str) -> bytes:
    try:
        payload = base64.b64decode(record["base64"], validate=True)
    except (KeyError, TypeError, ValueError) as exc:
        raise VerificationError(f"{label} base64 is malformed") from exc
    if (
        type(record.get("bytes")) is not int
        or len(payload) != record["bytes"]
        or sha256(payload) != record.get("sha256")
        or payload.decode("utf-8", errors="strict") != record.get("content_utf8")
    ):
        fail(f"{label} identity or decoded content differs")
    return payload


def validate_record(record: dict[str, Any]) -> None:
    """Validate all closure semantics independently of the outer byte identity."""
    if not typed_equal(record, EXPECTED_RECORD):
        fail("closure semantic record differs from the exact frozen record")
    if record["schema"] != EXPECTED_SCHEMA or record["status"] != EXPECTED_STATUS:
        fail("closure schema or status differs")
    invocation = record["invocation"]
    stdout = _decode_stream(invocation["raw_stdout"], "raw stdout")
    stderr = _decode_stream(invocation["raw_stderr"], "raw stderr")
    terminal = _decode_stream(record["failure"]["terminal_stderr"], "terminal stderr")
    if stderr != terminal:
        fail("terminal stderr is not the exact raw stderr")
    if stdout != b"ATTEMPT009_PREFLIGHT_UTC=2026-08-20T10:30:18Z\n":
        fail("raw stdout is not the exact sole UTC line")
    markers = record["observation"]["marker_observations"]
    for marker in markers["absent_stdout_markers"]:
        if marker.encode("ascii") in stdout:
            fail(f"declared-absent stdout marker is present: {marker}")
    if markers["observed_stdout_markers"] != [stdout.decode("ascii").rstrip("\n")]:
        fail("observed stdout marker ledger differs")
    materialized = record["frozen_inputs"]["transport"]["materialized_driver"]
    stdin = invocation["ssh_stdin"]
    if (
        stdin["total_bytes"] != materialized["bytes"]
        or stdin["confirmed_bytes"] != materialized["bytes"]
        or stdin["authenticated_sha256"] != materialized["sha256"]
    ):
        fail("SSH stdin identity differs from the materialized driver")
    absences = record["observation"][
        "attempt009_preflight_absences_established_before_failure"
    ]
    if absences["run002_results_root"] != (f"{absences['root']}/results/m4-v2-run-002"):
        fail("attempt-009 run-002 results-root path differs")
    producer = record["frozen_inputs"]["historical_producer"]
    if producer["nested_recursive_sorted_key_order"] != sorted(
        producer["nested_observation_key_order"]
    ):
        fail("declared recursive sorted key order is incorrect")
    if (
        producer["nested_observation_key_order"]
        == producer["nested_recursive_sorted_key_order"]
    ):
        fail("historical producer order is not demonstrably incompatible")
    causal = record["failure"]["causal_interpretation"]
    if not (
        causal["authentic_producer_and_reached_validator_are_source_incompatible"]
        and causal["failure_consistent_with_source_incompatibility"]
        and causal["source_incompatibility_sufficient_to_explain_observed_branch"]
    ) or any(
        (
            causal["actual_remote_record_exact_bytes_captured"],
            causal["actual_remote_record_exact_sha256_captured"],
            causal["actual_remote_record_semantics_authenticated"],
            causal[
                "authentic_attempt007_output_exactly_matched_current_remote_record_established"
            ],
            causal["current_remote_record_drift_excluded"],
            causal["observed_remote_record_nonfinite_json_constants_excluded"],
            causal["unique_remote_record_cause_established"],
        )
    ):
        fail("causal claim boundary differs")
    boundary = record["observation"]["explicit_attempt009_namespace_creation_boundary"]
    if not (
        boundary["failure_call_line"]
        < record["observation"]["prewrite_diagnostic_build_line"]
        < boundary["preflight_ok_line"]
        < boundary["first_explicit_attempt009_creation_line"]
    ):
        fail("source write-boundary chronology differs")
    if any(
        (
            boundary["first_explicit_attempt009_creation_reached"],
            boundary["preflight_ok_reached"],
            record["observation"]["prewrite_diagnostic_build_reached"],
            record["observation"]["current_remote_state_reauthenticated_after_failure"],
            record["observation"]["postfailure_attempt009_absence_reauthenticated"],
            record["observation"]["additional_remote_inventory_deltas_excluded"],
        )
    ):
        fail("failure-boundary or remote-reauth limitation flags differ")
    if any(record["authority"].values()) or any(record["stage_accounting"].values()):
        fail("authority or stage-accounting false boundary differs")
    if (
        invocation["controller_exit_status"] != 1
        or invocation["outer_ssh_process_status"] != 1
    ):
        fail("terminal exit status differs")
    if invocation["invocation_count"] != 1 or invocation["automatic_retry_performed"]:
        fail("single-invocation no-retry contract differs")
    history = record["construction_history"]
    if (
        not history["local_only_repair"]
        or history["remote_action_performed_while_constructing_closure"]
        or history["placeholder"]["bytes"] != 0
        or history["placeholder"]["sha256"] != sha256(b"")
    ):
        fail("zero-byte placeholder or local-only repair history differs")


SOURCE_IDENTITIES = {
    "m4-run002-q4-qualify-9c920868-attempt-007.sh": (
        146_266,
        "cb5a6fa7f9e9d5977c77740d30bddde2dc2e6a59083c586da6e47b26def1635d",
    ),
    "m4-run002-q7-qualify-4082134d8c6b-attempt-009-v2.sh": (
        189_409,
        "60cc36f3308b32d900ced0cae85932c032134c02e44f4584b7d619b320c5c801",
    ),
    "q7-attempt009-materialize-launch-v1.ps1": (
        77_088,
        "53795dbbdd1e124e4ee5239928ebeeaf5e7386d0e56b40950c3bdcebbd009f28",
    ),
    "q7-attempt009-one-connection-driver-v1.materialized-v1.sh": (
        904_458,
        "a7778fd0a104cdb918a6f48703f788982bc06eacec116bb7981496cffcbdedf6",
    ),
    "q7-attempt009-one-connection-driver-v1.template.sh": (
        143_683,
        "7f906fd5b8687e4d8bcbdd20a83ae88d80e183092c08ba5251150b4a1d002eaf",
    ),
}


def _stable_read(path: Path, expected_bytes: int, expected_sha256: str) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        fail(f"source is not a regular non-symlink file: {path}")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after_fd = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_path = path.lstat()

    def identity(value: os.stat_result) -> tuple[int, int, int, int, int, int, int]:
        return (
            value.st_dev,
            value.st_ino,
            value.st_mode,
            value.st_nlink,
            value.st_size,
            value.st_mtime_ns,
            value.st_ctime_ns,
        )

    if not (
        identity(before)
        == identity(opened)
        == identity(after_fd)
        == identity(after_path)
    ):
        fail(f"source identity changed during stable read: {path}")
    data = b"".join(chunks)
    if len(data) != expected_bytes or sha256(data) != expected_sha256:
        fail(f"source byte identity differs: {path}")
    return data


def _source_lines(payload: bytes, label: str) -> list[str]:
    try:
        return payload.decode("utf-8", errors="strict").splitlines()
    except UnicodeDecodeError as exc:
        raise VerificationError(f"{label} is not UTF-8 source text") from exc


def _require_line(
    lines: list[str], line_number: int, expected: str, label: str
) -> None:
    if (
        type(line_number) is not int
        or line_number < 1
        or line_number > len(lines)
        or lines[line_number - 1] != expected
    ):
        fail(f"{label} line {line_number} differs")


def _require_lines(lines: list[str], expected: dict[int, str], label: str) -> None:
    for line_number, text in expected.items():
        _require_line(lines, line_number, text, label)


def _require_line_prefix(
    lines: list[str], line_number: int, prefix: str, label: str
) -> str:
    if (
        type(line_number) is not int
        or line_number < 1
        or line_number > len(lines)
        or not lines[line_number - 1].startswith(prefix)
    ):
        fail(f"{label} line {line_number} prefix differs")
    return lines[line_number - 1]


def validate_source_payloads(payloads: dict[str, bytes]) -> None:
    """Bind every causal claim to the exact line in each frozen source."""
    if set(payloads) != set(SOURCE_IDENTITIES):
        fail("causal source payload set differs")

    producer_meta = EXPECTED_RECORD["frozen_inputs"]["historical_producer"]
    producer_lines = _source_lines(
        payloads["m4-run002-q4-qualify-9c920868-attempt-007.sh"],
        "historical producer",
    )
    _require_lines(
        producer_lines,
        {
            1617: "one_shot_observation() {",
            1618: "  local observed",
            1619: "  verify_claim_state",
            1620: "  observed=\"$(utc_now)\" || die 'Could not timestamp one-shot state.'",
            1622: "}",
            1975: "FINAL_ONE_SHOT=\"$(one_shot_observation)\" || die 'Could not capture final host one-shot state.'",
            1976: "readonly FINAL_ONE_SHOT",
            1977: 'assert_absent "${SCRATCH}/post-builder-one-shot-state.json"',
            1978: 'printf \'{"observation":%s,"scope":"post-Q4-builder retained host closure; outside the Q4 record"}\\n\' \\',
            1979: '  "${FINAL_ONE_SHOT}" >"${SCRATCH}/post-builder-one-shot-state.json"',
        },
        "historical producer",
    )
    literal = _require_line_prefix(
        producer_lines,
        producer_meta["one_shot_literal_line"],
        f"  {producer_meta['one_shot_literal_prefix']}",
        "historical producer one-shot literal",
    )
    key_tokens = [f'"{key}"' for key in producer_meta["nested_observation_key_order"]]
    key_positions = [literal.find(token) for token in key_tokens]
    if -1 in key_positions or key_positions != sorted(key_positions):
        fail("historical producer nested observation key order differs at line 1621")
    if producer_meta["wrapper_write_lines"] != "1975-1979" or not producer_lines[
        1977
    ].startswith(producer_meta["wrapper_write_prefix"]):
        fail("historical wrapper-write line metadata differs")

    materialized_lines = _source_lines(
        payloads["q7-attempt009-one-connection-driver-v1.materialized-v1.sh"],
        "materialized driver",
    )
    reached = EXPECTED_RECORD["failure"]["reached_validator"]
    _require_lines(
        materialized_lines,
        {
            reached[
                "error_prefix_line"
            ]: '    raise SystemExit(f"prior attempt-007 post-builder record error: {message}")',
            997: "try:",
            998: '    text = data.decode("ascii", errors="strict")',
            999: "    record = json.loads(text, object_pairs_hook=reject_duplicates)",
            1000: "except (UnicodeDecodeError, json.JSONDecodeError) as exc:",
            1001: '    fail(f"record is not strict ASCII JSON: {exc}")',
            reached["recursive_sort_comparison_lines"][
                0
            ]: 'if text != json.dumps(record, sort_keys=True, separators=(",", ":")) + "\\n":',
            reached["recursive_sort_comparison_lines"][
                1
            ]: '    fail("record is not canonical compact sorted JSON plus LF")',
            reached[
                "first_semantic_check_line"
            ]: 'if type(record) is not dict or set(record) != {"observation", "scope"}:',
            1128: "  verify_prior007_post_builder_record",
            1209: '  assert_absent "${RUN002_RESULTS}"',
            2481: "verify_utc_window",
            2514: "/usr/bin/printf '%s\\n' \"${PREWRITE_DIAGNOSTIC_FRAME}\"",
            12446: "/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin \\",
            12447: '  /usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}" \\',
            12448: "  22d6e041d89bfc14734f38f8f4490966fede23e801716486c0acf3b83a52643b 113869",
        },
        "materialized driver",
    )
    if reached["call_line"] != 2486:
        fail("reached-validator call-line metadata differs")
    _require_line(
        materialized_lines,
        reached["call_line"],
        "verify_preserved_attempt007",
        "materialized reached-validator call",
    )
    boundary = EXPECTED_RECORD["observation"][
        "explicit_attempt009_namespace_creation_boundary"
    ]
    _require_lines(
        materialized_lines,
        {
            84: 'readonly RUN002_RESULTS="${ROOT}/results/m4-v2-run-002"',
            boundary["package_absence_assertion_line"]: 'assert_absent "${PACKAGE}"',
            boundary[
                "preflight_absence_assertion_line"
            ]: "verify_qualification_absences",
            EXPECTED_RECORD["observation"][
                "prewrite_diagnostic_build_line"
            ]: 'PREWRITE_DIAGNOSTIC_FRAME="$(build_prewrite_diagnostic_frame)" \\',
            boundary[
                "preflight_ok_line"
            ]: "builtin printf 'ATTEMPT009_PREFLIGHT_OK package_tar_name=%s package_tar_bytes=%s package_tar_sha256=%s\\n' \\",
            2533: '  "${PACKAGE_TAR_NAME}" "${PACKAGE_TAR_BYTES}" "${PACKAGE_TAR_SHA256}"',
            boundary["first_explicit_attempt009_creation_line"]: boundary[
                "first_explicit_attempt009_creation_command"
            ],
        },
        "materialized write-boundary",
    )
    if (
        EXPECTED_RECORD["frozen_inputs"]["latent_incompatible_validators"][2][
            "materialized_qualifier_invocation_lines"
        ]
        != "12446-12448"
    ):
        fail("materialized qualifier-invocation line metadata differs")

    template_lines = _source_lines(
        payloads["q7-attempt009-one-connection-driver-v1.template.sh"],
        "driver template",
    )
    _require_lines(
        template_lines,
        {
            1002: 'if text != json.dumps(record, sort_keys=True, separators=(",", ":")) + "\\n":',
            1003: '    fail("record is not canonical compact sorted JSON plus LF")',
            1987: "if (",
            1988: "    post_builder_text",
            1989: '    != json.dumps(post_builder_record, sort_keys=True, separators=(",", ":")) + "\\n"',
            1990: "):",
            1991: '    fail("post-builder record is not canonical compact sorted JSON plus LF")',
        },
        "driver template validators",
    )
    _require_lines(
        materialized_lines,
        {
            1987: "if (",
            1988: "    post_builder_text",
            1989: '    != json.dumps(post_builder_record, sort_keys=True, separators=(",", ":")) + "\\n"',
            1990: "):",
            1991: '    fail("post-builder record is not canonical compact sorted JSON plus LF")',
        },
        "materialized integrated validator",
    )

    qualifier_lines = _source_lines(
        payloads["m4-run002-q7-qualify-4082134d8c6b-attempt-009-v2.sh"],
        "attempt-009 qualifier",
    )
    _require_lines(
        qualifier_lines,
        {
            421: 'if text != json.dumps(record, sort_keys=True, separators=(",", ":")) + "\\n":',
            422: '    fail("record is not canonical compact sorted JSON plus LF")',
        },
        "attempt-009 qualifier validator",
    )

    controller_lines = _source_lines(
        payloads["q7-attempt009-materialize-launch-v1.ps1"],
        "attempt-009 controller",
    )
    _require_lines(
        controller_lines,
        {
            500: "function Get-CanonicalJsonBytes {",
            501: "    param(",
            502: "        [Parameter(Mandatory = $true)] $Value,",
            503: "        [Parameter(Mandatory = $true)][bool] $AppendLf",
            504: "    )",
            505: "    Add-Type -AssemblyName System.Web.Extensions",
            506: "    $serializer = New-Object Web.Script.Serialization.JavaScriptSerializer",
            507: "    $serializer.MaxJsonLength = 8000000",
            508: "    $serializer.RecursionLimit = 256",
            509: "    $rendered = $serializer.Serialize($Value)",
            510: "    $rendered = $rendered.Replace('\\u003e', '>').Replace('\\u003c', '<')",
            511: "    $rendered = $rendered.Replace('\\u0026', '&')",
            512: "    $rendered = $rendered.Replace('\\u0027', [string][char] 39)",
            513: "    if ($AppendLf) {",
            514: "        $rendered += [string][char] 10",
            515: "    }",
            516: "    return ,$Utf8Strict.GetBytes($rendered)",
            517: "}",
            776: "    [byte[]] $semanticBytes = Get-CanonicalJsonBytes $Record $true",
            777: "    if (",
            778: "        $ManifestEntry['size'] -ne $semanticBytes.LongLength -or",
            779: "        $ManifestEntry['sha256'] -cne (Get-Sha256Hex $semanticBytes)",
            780: "    ) {",
            781: "        Stop-Materializer 'prior007 post-builder semantic record does not match its manifest bytes'",
        },
        "attempt-009 controller validator",
    )


def verify_source_proof(source_root: Path) -> None:
    payloads = {
        name: _stable_read(source_root / name, size, digest)
        for name, (size, digest) in SOURCE_IDENTITIES.items()
    }
    validate_source_payloads(payloads)


def verify_closure(path: Path, source_root: Path | None = None) -> dict[str, Any]:
    if path.name != CLOSURE_NAME:
        fail("closure filename differs")
    data = _stable_read(path, EXPECTED_BYTES, EXPECTED_SHA256)
    record = strict_json(data, "closure")
    validate_record(record)
    source_verified = False
    if source_root is not None:
        verify_source_proof(source_root.resolve(strict=True))
        source_verified = True
    return {
        "closure_bytes": len(data),
        "closure_sha256": sha256(data),
        "failure_observed_date_utc": record["failure_observed_date_utc"],
        "schema": EXPECTED_SCHEMA,
        "causal_source_files_reauthenticated": source_verified,
        "status": RESULT_STATUS,
        "version": 1,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--closure", required=True, type=Path)
    parser.add_argument("--source-root", type=Path)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        result = verify_closure(args.closure, args.source_root)
    except (OSError, VerificationError) as exc:
        print(f"VERIFICATION_ERROR: {exc}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(
        json.dumps(
            result,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
        + b"\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
