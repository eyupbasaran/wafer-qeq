#!/usr/bin/env python3
"""Verify the exact source-and-transcript Q7 attempt-008 failure closure."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any

CLOSURE_NAME = (
    "m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json"
)
EXPECTED_BYTES = 14_847
EXPECTED_SHA256 = "0db64175b108c8c59929c58ed08a59424ca5d2e1c97e46ade000d62fc0a578ee"
EXPECTED_G12 = "4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e"
EXPECTED_G12_TREE = "b5205b43444c042836e550c5dd0378aaaa954ea5"
EXPECTED_SCHEMA = (
    "waferqeq.m4-run002-q7-attempt008-prior-attempt007-scratch-"
    "inventory-failure-closure.v1"
)
EXPECTED_STATUS = (
    "consumed-terminal-compiler-free-q7-preserved-scratch-inventory-failure"
)
RESULT_SCHEMA = (
    "waferqeq.m4-run002-q7-attempt008-prior-attempt007-scratch-"
    "inventory-failure-closure-verification.v1"
)
RESULT_STATUS = (
    "verified-consumed-terminal-compiler-free-q7-preserved-scratch-inventory-failure"
)
EXPECTED_CLAIM_BOUNDARY = (
    "Compiler-free source-and-transcript closure of the single consumed Q7 "
    "attempt-008 qualifier invocation. It records a terminal preserved-attempt-007 "
    "SCRATCH inventory rejection after the outer read-only preflight and no-clobber "
    "attempt-008 package and G12 bundle transport. The failure occurred before the "
    "qualifier's first possible attempt-008 namespace write. The exact post-failure "
    "remote inventory was not reauthenticated, and additional remote inventory "
    "deltas are not excluded. This is not a Q7 pass, a compilation result, a "
    "Cerebras simulator or runtime result, a timing result, a chemistry or "
    "performance result, a run-002 claim, a wrapper result, or a physical WSE-3 "
    "observation."
)
EXPECTED_AUTHORITY = {
    "automatic_retry_authorized": False,
    "cerebras_runtime_materialization_authorized": False,
    "cleanup_authorized": False,
    "compile_authorized": False,
    "fabric_simulator_execution_authorized": False,
    "outcome_access_authorized": False,
    "physical_wse3_execution_authorized": False,
    "post_failure_remote_write_authorized": False,
    "retained_timing_authorized": False,
    "run002_claim_creation_authorized": False,
    "run002_wrapper_execution_authorized": False,
}
EXPECTED_SEVEN = [
    "logs",
    "logs/bundle-verify.exit-status",
    "logs/bundle-verify.stderr",
    "logs/bundle-verify.stdout",
    "logs/clone.exit-status",
    "logs/clone.stderr",
    "logs/clone.stdout",
]
EXPECTED_EIGHT = EXPECTED_SEVEN + ["post-builder-one-shot-state.json"]
EXPECTED_PACKAGE = [
    {
        "bytes": 113_869,
        "mode": "0400",
        "name": "m4-run002-q7-build-4082134d8c6b-v1.py",
        "sha256": "b4efa4d299e6df96566b6924bcf2a8e1b13c977ecc4fc71aeb5600681bdfe6de",
    },
    {
        "bytes": 166_440,
        "mode": "0400",
        "name": "m4-run002-q7-qualify-4082134d8c6b-attempt-008-v1.sh",
        "sha256": "b957a8bf3ecddedb813ab31115b5b310dce7bc12ccfcccf7b87321fc4002f464",
    },
    {
        "bytes": 26_816,
        "mode": "0400",
        "name": "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
        "sha256": "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48",
    },
    {
        "bytes": 17_802,
        "mode": "0400",
        "name": "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
        "sha256": "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1",
    },
    {
        "bytes": 18_933,
        "mode": "0400",
        "name": "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json",
        "sha256": "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b",
    },
    {
        "bytes": 29_339,
        "mode": "0400",
        "name": "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json",
        "sha256": "e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a",
    },
    {
        "bytes": 14_582,
        "mode": "0400",
        "name": "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json",
        "sha256": "38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8",
    },
    {
        "bytes": 6_400,
        "mode": "0400",
        "name": "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
        "sha256": "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e",
    },
    {
        "bytes": 16_408,
        "mode": "0400",
        "name": "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
        "sha256": "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0",
    },
    {
        "bytes": 21_189,
        "mode": "0400",
        "name": "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py",
        "sha256": "8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9",
    },
    {
        "bytes": 32_906,
        "mode": "0400",
        "name": "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py",
        "sha256": "04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3",
    },
    {
        "bytes": 26_620,
        "mode": "0400",
        "name": "verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py",
        "sha256": "416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10",
    },
]
STDOUT_LINES = [
    "ATTEMPT008_PREFLIGHT_UTC=2026-08-19T18:13:41Z",
    (
        "ATTEMPT008_PREFLIGHT_OK package_tar_name=wafer-qeq-m4-q7-package-"
        "4082134d8c6b-attempt-008.tar package_tar_bytes=501760 package_tar_sha256="
        "f85c3397a9127dc5ea2746221be6e4c7ea5ec67deaf69df8bd4e604ea6c6b172"
    ),
    "ATTEMPT008_PREFLIGHT_UTC=2026-08-19T18:13:50Z",
    "ATTEMPT008_PRELAUNCH_OK",
]
STDOUT = ("\n".join(STDOUT_LINES) + "\n").encode("ascii")
STDERR = (
    "QUALIFICATION_ERROR: Preserved successful attempt-007 SCRATCH inventory differs.\n"
).encode("ascii")


class ClosureVerificationError(ValueError):
    """The closure violates its exact immutable contract."""


def fail(message: str) -> None:
    raise ClosureVerificationError(message)


def require_exact(actual: object, expected: object, label: str) -> None:
    if type(actual) is not type(expected) or actual != expected:
        fail(f"{label} differs")


def reject_float(value: str) -> None:
    fail(f"floating-point JSON number is forbidden: {value}")


def reject_constant(value: str) -> None:
    fail(f"non-finite JSON constant is forbidden: {value}")


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            fail(f"duplicate JSON key is forbidden: {key}")
        result[key] = value
    return result


def metadata_key(value: os.stat_result) -> tuple[int, ...]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_mode,
        value.st_uid,
        value.st_gid,
        value.st_nlink,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def stable_read(path: Path) -> bytes:
    pre = os.lstat(path)
    if stat.S_ISLNK(pre.st_mode) or not stat.S_ISREG(pre.st_mode):
        fail(f"closure is not a regular non-symlink file: {path}")
    if os.name == "posix":
        if getattr(os, "O_NOFOLLOW", None) is None:
            fail("O_NOFOLLOW is unavailable on the replay host")
        if stat.S_IMODE(pre.st_mode) != 0o400 or pre.st_nlink != 1:
            fail("packaged closure mode or link count differs")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        before = os.fstat(descriptor)
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 65_536)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    post = os.lstat(path)
    if not (
        metadata_key(pre)
        == metadata_key(before)
        == metadata_key(after)
        == metadata_key(post)
    ):
        fail("closure metadata changed across the stable read")
    raw = b"".join(chunks)
    if len(raw) != post.st_size:
        fail("closure byte count differs from stable metadata")
    return raw


def strict_json(raw: bytes) -> dict[str, Any]:
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
        fail("closure must have exactly one final LF")
    if b"\r" in raw or b"\0" in raw:
        fail("closure must be LF-only and NUL-free")
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as error:
        raise ClosureVerificationError("closure is not ASCII") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=unique_object,
            parse_float=reject_float,
            parse_constant=reject_constant,
        )
    except (json.JSONDecodeError, TypeError) as error:
        raise ClosureVerificationError("closure is not strict JSON") from error
    if type(value) is not dict:
        fail("closure top level is not an object")
    canonical = (
        json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("ascii")
    if raw != canonical:
        fail("closure is not canonical sorted JSON")
    return value


def validate_stream(
    value: object, expected: bytes, lines: list[str] | None, label: str
) -> None:
    if type(value) is not dict:
        fail(f"{label} is not an object")
    require_exact(value.get("bytes"), len(expected), f"{label} bytes")
    require_exact(
        value.get("sha256"), hashlib.sha256(expected).hexdigest(), f"{label} SHA-256"
    )
    require_exact(
        value.get("base64"),
        base64.b64encode(expected).decode("ascii"),
        f"{label} base64",
    )
    try:
        decoded = base64.b64decode(value["base64"], validate=True)
    except (ValueError, TypeError) as error:
        raise ClosureVerificationError(f"{label} base64 is invalid") from error
    require_exact(decoded, expected, f"{label} decoded bytes")
    if lines is None:
        require_exact(
            value.get("content_utf8"), expected.decode("ascii"), f"{label} text"
        )
    else:
        require_exact(value.get("lines_utf8"), lines, f"{label} lines")


def validate_record(record: dict[str, Any]) -> None:
    require_exact(
        set(record),
        {
            "artifact_id",
            "attempt",
            "authority",
            "claim_boundary",
            "failure",
            "frozen_inputs",
            "invocation",
            "observation",
            "recorded_date_utc",
            "schema",
            "stage_accounting",
            "status",
            "version",
        },
        "top-level keys",
    )
    require_exact(
        record["artifact_id"],
        "m4-run002-q7-attempt008-prior-attempt007-scratch-inventory-"
        "failure-closure-v1-4082134d8c6b",
        "artifact id",
    )
    require_exact(record["schema"], EXPECTED_SCHEMA, "schema")
    require_exact(record["status"], EXPECTED_STATUS, "status")
    require_exact(record["version"], 1, "version")
    require_exact(record["recorded_date_utc"], "2026-08-19", "recorded date")
    require_exact(record["claim_boundary"], EXPECTED_CLAIM_BOUNDARY, "claim boundary")
    require_exact(record["authority"], EXPECTED_AUTHORITY, "authority")
    require_exact(
        record["attempt"],
        {
            "governance_commit": EXPECTED_G12,
            "identifier": "attempt-008",
            "qualification": "Q7",
            "qualification_namespace": {"attempt": 8, "series": "q7"},
            "source_branch": "agent/m4-sparse-multicast-v2",
            "source_tree": EXPECTED_G12_TREE,
        },
        "attempt",
    )

    failure = record["failure"]
    require_exact(
        failure["failure_class"],
        "preserved-attempt007-scratch-inventory-contract-mismatch",
        "failure class",
    )
    require_exact(
        failure["stage"], "qualifier-preserved-attempt007-preflight", "failure stage"
    )
    frozen_contract = failure["frozen_qualifier_contract"]
    require_exact(
        frozen_contract["actual_inventory_captured"], False, "actual inventory captured"
    )
    require_exact(frozen_contract["comparison_line"], 1209, "failure comparison line")
    require_exact(
        frozen_contract["expected_inventory"],
        EXPECTED_SEVEN,
        "erroneous seven-entry inventory",
    )
    require_exact(
        failure["interpretation_boundary"],
        {
            "additional_remote_inventory_deltas_excluded": False,
            "attempt008_downstream_namespace_creation_observed": False,
            "canonical_prior_attempt007_scratch_invalid_established": False,
            "current_remote_state_reauthenticated_after_failure": False,
            "failure_explained_by_frozen_expected_inventory_omission": True,
            "q7_scientific_contract_invalid_established": False,
            "run002_claim_created_established": False,
        },
        "interpretation boundary",
    )
    require_exact(
        failure["terminal_stderr"],
        {
            "bytes": len(STDERR),
            "content_utf8": STDERR.decode("ascii"),
            "sha256": hashlib.sha256(STDERR).hexdigest(),
        },
        "terminal stderr",
    )

    frozen = record["frozen_inputs"]
    require_exact(
        frozen["package"]["inventory"], EXPECTED_PACKAGE, "attempt008 package inventory"
    )
    require_exact(
        frozen["package"]["member_count"], 12, "attempt008 package member count"
    )
    require_exact(
        frozen["package"]["inventory_complete_at_prelaunch"],
        True,
        "package completeness",
    )
    require_exact(
        frozen["package"]["member_contract"],
        {
            "group": "ubuntu",
            "mode": "0400",
            "nlink": 1,
            "owner": "ubuntu",
            "symlink": False,
            "type": "regular",
        },
        "package member contract",
    )
    require_exact(frozen["g12_bundle"]["bytes"], 3_704_752, "bundle bytes")
    require_exact(
        frozen["g12_bundle"]["sha256"],
        "535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90",
        "bundle SHA-256",
    )
    require_exact(frozen["g12_bundle"]["nlink"], 1, "bundle link count")
    require_exact(frozen["g12_bundle"]["mode"], "0400", "bundle mode")
    require_exact(
        frozen["g12_bundle"]["sole_ref_commit"], EXPECTED_G12, "bundle commit"
    )
    require_exact(frozen["host_machine_id"]["bytes"], 33, "host machine-id bytes")
    require_exact(
        frozen["host_machine_id"]["sha256"],
        "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968",
        "host machine-id SHA-256",
    )
    proof = frozen["prior_attempt007_source_proof"]
    require_exact(proof["qualifier"]["bytes"], 146_266, "attempt007 qualifier bytes")
    require_exact(
        proof["qualifier"]["sha256"],
        "cb5a6fa7f9e9d5977c77740d30bddde2dc2e6a59083c586da6e47b26def1635d",
        "attempt007 qualifier SHA-256",
    )
    require_exact(
        proof["driver_template"]["sha256"],
        "7ee20f0e64758c7de2fffb7bfadc9cca9c500c3998e16a6fd0502c76c577b6e2",
        "attempt007 driver-template SHA-256",
    )
    require_exact(
        proof["driver_materialized"]["sha256"],
        "f0588c3fd3388e05e808920d1f07f4f482c740f0cce36555d83a9fd87270877c",
        "attempt007 materialized-driver SHA-256",
    )
    require_exact(proof["q6"]["bytes"], 29_374, "attempt007 Q6 bytes")
    require_exact(
        proof["q6"]["sha256"],
        "9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212",
        "attempt007 Q6 SHA-256",
    )
    transport = frozen["transport"]
    expected_transport = {
        "controller": (
            41_266,
            "5348b0b7f059064270948c9531db27d5751180662e14cc8cf9b9b574a33c474f",
        ),
        "known_hosts": (
            95,
            "54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd",
        ),
        "local_harness": (
            23_139,
            "8d8bad6dfae7b2d4ec08ee1976370d238e6bf6a267f29fe73f85ecf045e52424",
        ),
        "materialized_driver": (
            5_781_880,
            "fa5a93db2738a017de29debac76eb864d387c9a51a7657fdc26d850f6964d8b5",
        ),
        "package_builder": (
            11_723,
            "603ddd391893dbceaf3f5ba26aeebb5e11ac20c970edfc3b77d529920e0643ef",
        ),
        "package_tar": (
            501_760,
            "f85c3397a9127dc5ea2746221be6e4c7ea5ec67deaf69df8bd4e604ea6c6b172",
        ),
        "template": (
            99_468,
            "5368b087ee5e535c2a328b645dab728c9651f6f3366951c40521296b15da04f7",
        ),
    }
    for name, (size, digest) in expected_transport.items():
        require_exact(transport[name]["bytes"], size, f"{name} bytes")
        require_exact(transport[name]["sha256"], digest, f"{name} SHA-256")

    invocation = record["invocation"]
    validate_stream(invocation["raw_stdout"], STDOUT, STDOUT_LINES, "raw stdout")
    validate_stream(invocation["raw_stderr"], STDERR, None, "raw stderr")
    require_exact(invocation["invocation_count"], 1, "invocation count")
    require_exact(invocation["outer_ssh_process_status"], 1, "SSH status")
    require_exact(invocation["controller_exit_status"], 1, "controller status")
    require_exact(invocation["ssh_stdin_total_bytes"], 5_781_880, "stdin total")
    require_exact(invocation["ssh_stdin_confirmed_bytes"], 5_781_880, "stdin confirmed")
    require_exact(
        invocation["ssh_stdin_authenticated_sha256"],
        "fa5a93db2738a017de29debac76eb864d387c9a51a7657fdc26d850f6964d8b5",
        "stdin SHA-256",
    )
    require_exact(invocation["automatic_retry_performed"], False, "automatic retry")
    require_exact(
        invocation["remote_completion_marker_observed"], False, "completion marker"
    )
    require_exact(
        invocation["local_retrieved_output"]["absent"], True, "retrieved output absence"
    )

    observation = record["observation"]
    require_exact(
        observation["additional_remote_inventory_deltas_excluded"],
        False,
        "additional deltas excluded",
    )
    require_exact(
        observation["current_remote_state_reauthenticated_after_failure"],
        False,
        "remote reauthentication",
    )
    require_exact(
        observation["exact_post_builder_record_identity_observed"],
        False,
        "post-builder identity observation",
    )
    require_exact(
        observation["canonical_prior_attempt007_scratch_contract"][
            "expected_full_inventory"
        ],
        EXPECTED_EIGHT,
        "canonical eight-entry inventory",
    )
    require_exact(
        observation["canonical_prior_attempt007_scratch_contract"][
            "post_builder_record_scope"
        ],
        "post-Q4-builder retained host closure; outside the Q4 record",
        "post-builder scope",
    )
    require_exact(
        observation["frozen_attempt008_write_order"],
        {
            "failure_comparison_line": 1209,
            "first_possible_qualifier_write_line": 1284,
            "root_creation_line": 1332,
            "scratch_creation_line": 1323,
            "unbound_control_creation_line": 1483,
        },
        "attempt008 write order",
    )
    require_exact(
        observation["local_retrieved_output_absent_after_failure"],
        True,
        "local output absence",
    )
    stages = record["stage_accounting"]
    for key in (
        "attempt008_q7_record_created",
        "attempt008_root_creation_reached",
        "attempt008_scratch_creation_reached",
        "attempt008_unbound_control_creation_reached",
        "compiler_executed",
        "fabric_simulator_or_runtime_executed",
        "physical_wse3_executed",
        "retained_timing_executed",
        "run002_claim_creation_reached",
        "run002_wrapper_executed",
    ):
        require_exact(stages[key], False, f"stage boundary {key}")
    require_exact(
        stages["attempt008_package_transport_completed"], True, "package transport"
    )
    require_exact(
        stages["attempt008_bundle_transport_completed"], True, "bundle transport"
    )
    require_exact(stages["attempt008_qualifier_started"], True, "qualifier start")


def load_closure(path: Path) -> dict[str, Any]:
    raw = stable_read(path)
    if len(raw) != EXPECTED_BYTES:
        fail("closure byte length differs")
    if hashlib.sha256(raw).hexdigest() != EXPECTED_SHA256:
        fail("closure SHA-256 differs")
    record = strict_json(raw)
    validate_record(record)
    return record


def verify(path: Path) -> dict[str, Any]:
    record = load_closure(path)
    return {
        "additional_remote_inventory_deltas_excluded": False,
        "bytes": EXPECTED_BYTES,
        "compiler_executed": False,
        "failure_class": record["failure"]["failure_class"],
        "governance_commit": EXPECTED_G12,
        "physical_wse3_executed": False,
        "q7_record_created": False,
        "retained_timing_executed": False,
        "run002_claim_created": False,
        "run002_wrapper_executed": False,
        "schema": RESULT_SCHEMA,
        "sha256": EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": RESULT_STATUS,
        "version": 1,
    }


def require_isolated_cli() -> None:
    if (
        sys.flags.isolated != 1
        or sys.flags.ignore_environment != 1
        or sys.flags.no_user_site != 1
        or sys.flags.dont_write_bytecode != 1
    ):
        fail("CLI requires exact isolated no-bytecode flags: -I -B")


def main() -> int:
    try:
        require_isolated_cli()
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument(
            "--closure", type=Path, default=Path(__file__).with_name(CLOSURE_NAME)
        )
        arguments = parser.parse_args()
        result = verify(arguments.closure)
    except (OSError, ClosureVerificationError) as error:
        print(f"VERIFICATION_ERROR: {error}", file=sys.stderr)
        return 1
    print("RESULT_JSON=" + json.dumps(result, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
