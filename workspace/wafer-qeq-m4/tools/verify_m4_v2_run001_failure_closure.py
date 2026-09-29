from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tarfile
from typing import Any
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CLOSURE_RELATIVE = Path("provenance/m4/m4_v2_run001_failure_closure_v1.json")
MANIFEST_RELATIVE = Path(
    "provenance/m4/run001-evidence/"
    "m4_v2_run001_failure_archive_manifest_v1.json"
)
AMENDMENT_2_RELATIVE = Path(
    "experiments/006_cho105_sparse_wse/"
    "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md"
)
WRAPPER_RELATIVE = Path(
    "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast.sh"
)
PE_RELATIVE = Path(
    "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl"
)
ARCHIVE_NAME = "wafer-qeq-m4-run-001-compile-failure-478a8079.tar"
EXPECTED_CLOSURE_BYTES = 11482
EXPECTED_CLOSURE_SHA256 = (
    "881587d63b9992c04e4d7f8c51e12d78a595c1cb110cd56462556fc5eddc60c2"
)
EXPECTED_MANIFEST_BYTES = 9179
EXPECTED_MANIFEST_SHA256 = (
    "fc18d9ac472bd15c23d020f5780aa1e3c91e793dd912627dc93e56e511930c9f"
)
EXPECTED_ARCHIVE_BYTES = 133120
EXPECTED_ARCHIVE_SHA256 = (
    "e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3"
)
EXPECTED_HEAD = "478a8079a58af174afd9df70656c5badb7a4f3de"
EXPECTED_RECEIPT_SHA256 = (
    "93e579793a39d7fb49d89ade73caf9b6029db49c75c2e48273d25c0116d2be5b"
)
EXPECTED_OLD_PE_SHA256 = (
    "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012"
)
EXPECTED_NEW_PE_SHA256 = (
    "c1b3459769d9c957c50512870174596e82235eb233b93c0bc5c4468d4541a2b2"
)
EXPECTED_COMPILE_LOG_SHA256 = (
    "20eacf35b419d1ad7cc810dd3ebb6ca16fd2560426424abc4fe745bbe92b534a"
)
SOURCE_MANIFEST_MEMBER = (
    "wafer-qeq-m4-active-478a8079/results/m4-v2-run-001/logs/"
    "PRE_COMPILE_SOURCE_INPUTS.sha256"
)
COMPILE_LOG_MEMBER = (
    "wafer-qeq-m4-active-478a8079/results/m4-v2-run-001/logs/compile.log"
)
JUNIT_MEMBER = (
    "wafer-qeq-m4-active-478a8079/results/m4-v2-run-001/records/"
    "focused-tests.junit.xml"
)
JUNIT_AUDIT_MEMBER = (
    "wafer-qeq-m4-active-478a8079/results/m4-v2-run-001/logs/"
    "focused-tests-junit.log"
)
HOST_RECORD_MEMBER = (
    "wafer-qeq-m4-active-478a8079/results/m4-v2-run-001/records/"
    "host-record.json"
)
CLAIM_MEMBER = ".waferqeq-m4-v2-run-001.claim/claim.txt"
CLAIM_COPY_MEMBER = (
    "wafer-qeq-m4-active-478a8079/results/m4-v2-run-001/records/"
    "one-shot-claim.txt"
)
GATE_CLAIM_MEMBER = (
    ".waferqeq-m4-v2-run-001.claim/activation-gate-initial.json"
)
GATE_INITIAL_MEMBER = (
    "wafer-qeq-m4-active-478a8079/results/m4-v2-run-001/records/"
    "activation-gate-initial.json"
)
GATE_PRECOMPILE_MEMBER = (
    "wafer-qeq-m4-active-478a8079/results/m4-v2-run-001/records/"
    "activation-gate-before-compile.json"
)
EXPECTED_CLAIM_BYTES = (
    b"campaign_id=m4-v2-run-001\n"
    b"claimed_utc=2026-08-16T20:37:02Z\n"
    b"repository_head=478a8079a58af174afd9df70656c5badb7a4f3de\n"
    b"receipt_sha256=93e579793a39d7fb49d89ade73caf9b6029db49c75c2e48273d25c0116d2be5b\n"
)

EXPECTED_CAMPAIGN = {
    "id": "m4-v2-run-001",
    "repository_head": EXPECTED_HEAD,
    "branch": "agent/m4-sparse-multicast-v2",
    "remote": "https://github.com/eyupbasaran/wafer-qeq.git",
    "results_root": (
        "/home/ubuntu/wafer-qeq-m4-active-478a8079/results/m4-v2-run-001"
    ),
    "machine_global_claim": "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
    "consumed": True,
    "retry_authorized": False,
    "deletion_rename_or_reuse_authorized": False,
}
EXPECTED_CUSTODY = {
    "qualified_scientific_source_commit": (
        "edf1b4a21982f5297d543ef503b955961afc45c3"
    ),
    "prior_qualification_custody_commit": (
        "cb9e095478c3a28d90a6463b66e75bc9e53393af"
    ),
    "governance_repair_commit": (
        "0e57c690274b6c029608bd00be8df7ea61716012"
    ),
    "preactivation_qualification_commit": (
        "72f3362c348753322e7c1734d1a0d03667cbb2f0"
    ),
    "activation_commit": EXPECTED_HEAD,
    "amendment_2_sha256": (
        "57e76961de9d0aa961792667e0c1fcdd22538300af18d210c56abedbedc33889"
    ),
    "activation_receipt_sha256": EXPECTED_RECEIPT_SHA256,
    "wrapper_sha256": (
        "cbb4ea1ff148faa4c6733253137fb3655d89db325b0ecfb8e81a8dccaa4f15e5"
    ),
    "layout_sha256": (
        "a825887cf87d51b223c9d55121822b899eeebfe4921d173c12e5e0996307e701"
    ),
    "pe_sha256": EXPECTED_OLD_PE_SHA256,
    "pe_bytes": 30728,
}
EXPECTED_CLAIM = {
    "claimed_utc": "2026-08-16T20:37:02Z",
    "directory_mode": "0500",
    "files_mode": "0400",
    "claim_text_sha256": (
        "6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346"
    ),
    "activation_gate_initial_sha256": (
        "3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992"
    ),
    "parsed_fields": {
        "campaign_id": "m4-v2-run-001",
        "repository_head": EXPECTED_HEAD,
        "receipt_sha256": EXPECTED_RECEIPT_SHA256,
    },
}
EXPECTED_ENVIRONMENT = {
    "ssh_target": "ubuntu@16.171.34.189",
    "hostname": "ip-172-31-47-234",
    "machine_id_sha256": (
        "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"
    ),
    "sdk_sif_path": (
        "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
        "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
    ),
    "sdk_sif_sha256": (
        "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
    ),
    "cs_python_sha256": (
        "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
    ),
    "cslc_sha256": (
        "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
    ),
    "sdk_debug_shell_sha256": (
        "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
    ),
}
EXPECTED_PRECOMPILE_GATES = {
    "activation_gate_initial_sha256": (
        "3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992"
    ),
    "activation_gate_before_compile_sha256": (
        "3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992"
    ),
    "activation_gate_snapshots_identical": True,
    "focused_tests": {
        "tests": 171,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
        "junit_sha256": (
            "09503575e5b5323713e502b8534d16083773f8fbe0008559b2827df34f6d95bc"
        ),
    },
    "host_oracle": {
        "status": "oracle-ready",
        "record_sha256": (
            "aebba852a6abfe66feda7d845a207da0a217186cae2e7d3795481ddec3dabfce"
        ),
        "cycle_values_emitted": False,
        "timer_entry_points_launched": False,
    },
}
EXPECTED_SOURCE_MANIFEST_META = {
    "archive_member": SOURCE_MANIFEST_MEMBER,
    "bytes": 16587,
    "sha256": (
        "ac1beae7498eea19adc9e44318d33d8960bcc97c02fe180696a3ce721a02313e"
    ),
    "verified_at_initial_after_activation_gate_and_before_compile": True,
    "verification_logs_identical_sha256": (
        "1ebdeaef4360bfbc40d8f97fdd1a6d036f368712917c52ef4dbabd2cbf07ec3a"
    ),
}
EXPECTED_COMPILER_FAILURE = {
    "controlled_campaign_cslc_invocations_exactly": 1,
    "invocation_count_scope": (
        "One compiler-start marker in the retained controlled-campaign logs plus "
        "one cslc run_step in the frozen wrapper; no OS process-accounting trace "
        "was archived."
    ),
    "out_of_band_compiler_invocations_excluded": False,
    "compiler_observed": True,
    "compile_log_member": COMPILE_LOG_MEMBER,
    "compile_log_bytes": 779,
    "compile_log_sha256": EXPECTED_COMPILE_LOG_SHA256,
    "failing_path": (
        "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl"
    ),
    "line": 401,
    "column": 7,
    "source_line": "  var packed: i16 = 0;",
    "diagnostic": "Unexpected character at this location",
    "layout_cascades": [
        {
            "path": (
                "experiments/006_cho105_sparse_wse/"
                "layout_m4_sparse_multicast_v2.csl"
            ),
            "line": 85,
            "column": 7,
            "diagnostic": "failed to parse program requested here",
        },
        {
            "path": (
                "experiments/006_cho105_sparse_wse/"
                "layout_m4_sparse_multicast_v2.csl"
            ),
            "line": 71,
            "column": 1,
            "diagnostic": "failed to evaluate layout block",
        },
    ],
    "os_wait_status_observed": False,
    "os_wait_status": None,
    "wrapper_semantics_expected_exit_status": 2,
    "wrapper_semantics_is_not_os_wait_status": True,
    "terminal_step": "compile",
}
EXPECTED_DOWNSTREAM_ABSENCE = {
    "compiled_tree_audit_executed": False,
    "materialization_executed": False,
    "sdk_runtime_constructed": False,
    "sdk_runtime_loaded": False,
    "scientific_entrypoint_launched": False,
    "fabric_simulator_executed": False,
    "timer_free_qualification_executed": False,
    "retained_timing_executed": False,
    "aggregate_executed": False,
    "result_verification_executed": False,
    "chemistry_outcome_observed": False,
    "performance_outcome_observed": False,
    "physical_wse3_executed": False,
    "compiled_v2_directory_exists": True,
    "compiled_v2_bin_directory_empty": True,
    "compiled_v2_promotable": False,
    "compiled_v2_reusable": False,
    "post_failure_live_process_census_archived": False,
    "live_campaign_or_sdk_processes_after_audit": None,
}
EXPECTED_DIAGNOSIS = {
    "classification": "compiler-lexical-parse-failure",
    "evidence": (
        "The SDK 2.10 compiler caret points at the ASCII p in the standalone "
        "identifier token packed."
    ),
    "root_cause_hypothesis": (
        "The SDK 2.10 compiler treats packed as an invalid or reserved identifier."
    ),
    "confidence": "very-high",
    "repair_compiler_confirmed": False,
    "minimal_candidate_repair": {
        "scope": "V2 PE only",
        "rename": "packed -> packed_index",
        "code_token_occurrences": 12,
        "expected_repaired_pe_bytes": 30800,
        "expected_repaired_pe_sha256": EXPECTED_NEW_PE_SHA256,
        "scientific_logic_intended_unchanged": True,
    },
}
EXPECTED_ARCHIVE_BINDING = {
    "path": MANIFEST_RELATIVE.as_posix(),
    "bytes": EXPECTED_MANIFEST_BYTES,
    "sha256": EXPECTED_MANIFEST_SHA256,
    "external_archive_name": ARCHIVE_NAME,
    "external_archive_bytes": EXPECTED_ARCHIVE_BYTES,
    "external_archive_sha256": EXPECTED_ARCHIVE_SHA256,
}
EXPECTED_AUTHORITY = {
    "compiler_authorized": False,
    "materialization_authorized": False,
    "fabric_simulator_execution_authorized": False,
    "timer_free_qualification_authorized": False,
    "retained_timing_authorized": False,
    "outcome_access_authorized": False,
    "automatic_retry_authorized": False,
    "run001_deletion_or_reuse_authorized": False,
    "physical_wse3_execution_authorized": False,
}
EXPECTED_CLAIM_BOUNDARY = (
    "Terminal custody closure for the consumed run-001 compile syntax failure "
    "only. It establishes no compiled image, device correctness, Fabric "
    "Simulator timing, chemistry result, performance result, or physical WSE-3 "
    "observation, and grants no authority for a retry."
)
EXPECTED_MANIFEST_ARCHIVE = {
    "name": ARCHIVE_NAME,
    "bytes": EXPECTED_ARCHIVE_BYTES,
    "sha256": EXPECTED_ARCHIVE_SHA256,
    "format": "ustar",
    "member_count": 39,
    "deterministic_construction": {
        "names_sorted": True,
        "mtime_unix": 0,
        "uid": 0,
        "gid": 0,
    },
}


class ClosureVerificationError(RuntimeError):
    pass


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _reject_constant(value: str) -> None:
    raise ClosureVerificationError("non-finite JSON constant: " + value)


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ClosureVerificationError("duplicate JSON key: " + key)
        result[key] = value
    return result


def strict_json_bytes(payload: bytes, label: str) -> dict[str, Any]:
    try:
        value = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=_unique_pairs,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ClosureVerificationError(label + " is not strict UTF-8 JSON") from exc
    if type(value) is not dict:
        raise ClosureVerificationError(label + " must be a JSON object")
    return value


def _typed_equal(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        actual_dict = actual
        expected_dict = expected
        return set(actual_dict) == set(expected_dict) and all(
            _typed_equal(actual_dict[key], expected_dict[key])
            for key in expected_dict
        )
    if type(expected) is list:
        actual_list = actual
        expected_list = expected
        return len(actual_list) == len(expected_list) and all(
            _typed_equal(left, right)
            for left, right in zip(actual_list, expected_list, strict=True)
        )
    return actual == expected


def _require_exact(actual: object, expected: object, label: str) -> None:
    if not _typed_equal(actual, expected):
        raise ClosureVerificationError(label + " differs")


def _read_regular_once(path: Path) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    flags |= nofollow
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise ClosureVerificationError(
            str(path) + " cannot be opened as a non-symlink file"
        ) from exc
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ClosureVerificationError(str(path) + " is not a regular file")
        if not nofollow:
            linked = os.lstat(path)
            if stat.S_ISLNK(linked.st_mode):
                raise ClosureVerificationError(str(path) + " must not be a symlink")
            if (
                before.st_ino
                and linked.st_ino
                and (before.st_dev, before.st_ino) != (linked.st_dev, linked.st_ino)
            ):
                raise ClosureVerificationError(str(path) + " changed before read")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
        if (
            before.st_dev,
            before.st_ino,
            before.st_size,
            before.st_mtime_ns,
        ) != (
            after.st_dev,
            after.st_ino,
            after.st_size,
            after.st_mtime_ns,
        ):
            raise ClosureVerificationError(str(path) + " changed during read")
        payload = b"".join(chunks)
        if len(payload) != before.st_size:
            raise ClosureVerificationError(str(path) + " read length differs")
        return payload
    finally:
        os.close(descriptor)


def _regular_snapshot(
    path: Path, expected_bytes: int, expected_sha256: str
) -> bytes:
    payload = _read_regular_once(path)
    if len(payload) != expected_bytes or _sha256(payload) != expected_sha256:
        raise ClosureVerificationError(str(path) + " identity differs")
    return payload


def _amendment_2_contract() -> dict[str, Any]:
    payload = _read_regular_once(ROOT / AMENDMENT_2_RELATIVE)
    if _sha256(payload) != EXPECTED_CUSTODY["amendment_2_sha256"]:
        raise ClosureVerificationError("Amendment 2 identity differs")
    text = payload.decode("utf-8")
    begin = text.index("<!-- CONTRACT:BEGIN -->")
    end = text.index("<!-- CONTRACT:END -->", begin)
    fragment = text[begin:end]
    return strict_json_bytes(
        fragment[fragment.index("{") : fragment.rindex("}") + 1].encode("utf-8"),
        "Amendment 2 contract",
    )


def validate_closure_record(
    record: dict[str, Any],
    manifest: dict[str, Any],
    amendment_2_contract: dict[str, Any] | None = None,
) -> dict[str, Any]:
    _require_exact(
        set(record),
        {
            "schema",
            "version",
            "recorded_date_utc",
            "status",
            "campaign",
            "custody",
            "claim",
            "execution_environment",
            "precompile_gates",
            "source_manifest",
            "compiler_failure",
            "downstream_absence",
            "diagnosis",
            "archive_manifest",
            "authority",
            "claim_boundary",
        },
        "closure keys",
    )
    _require_exact(
        record["schema"],
        "waferqeq.m4-v2-run001-compile-failure-closure",
        "closure schema",
    )
    _require_exact(record["version"], 1, "closure version")
    _require_exact(
        record["recorded_date_utc"], "2026-08-16T20:56:37Z", "recorded date"
    )
    _require_exact(
        record["status"],
        "consumed-terminal-compile-syntax-failure",
        "closure status",
    )
    _require_exact(record["campaign"], EXPECTED_CAMPAIGN, "campaign")
    _require_exact(record["custody"], EXPECTED_CUSTODY, "custody")
    _require_exact(record["claim"], EXPECTED_CLAIM, "claim")
    _require_exact(
        record["execution_environment"], EXPECTED_ENVIRONMENT, "environment"
    )
    _require_exact(
        record["precompile_gates"], EXPECTED_PRECOMPILE_GATES, "precompile gates"
    )
    _require_exact(
        record["compiler_failure"], EXPECTED_COMPILER_FAILURE, "compiler failure"
    )
    _require_exact(
        record["downstream_absence"],
        EXPECTED_DOWNSTREAM_ABSENCE,
        "downstream absence",
    )
    _require_exact(record["diagnosis"], EXPECTED_DIAGNOSIS, "diagnosis")
    _require_exact(
        record["archive_manifest"], EXPECTED_ARCHIVE_BINDING, "archive binding"
    )
    _require_exact(record["authority"], EXPECTED_AUTHORITY, "authority")
    _require_exact(
        record["claim_boundary"], EXPECTED_CLAIM_BOUNDARY, "claim boundary"
    )
    source_manifest = record["source_manifest"]
    if type(source_manifest) is not dict:
        raise ClosureVerificationError("source manifest ledger must be an object")
    if set(source_manifest) != set(EXPECTED_SOURCE_MANIFEST_META) | {
        "amendment_2_source_bindings"
    }:
        raise ClosureVerificationError("source manifest ledger keys differ")
    for key, expected in EXPECTED_SOURCE_MANIFEST_META.items():
        _require_exact(source_manifest[key], expected, "source manifest " + key)
    bindings = source_manifest["amendment_2_source_bindings"]
    if type(bindings) is not dict or not bindings:
        raise ClosureVerificationError("Amendment 2 source bindings are absent")
    contract = amendment_2_contract or _amendment_2_contract()
    _require_exact(
        bindings,
        contract.get("source_bindings"),
        "historical Amendment 2 source bindings",
    )
    for path, digest in bindings.items():
        if (
            type(path) is not str
            or path.startswith("/")
            or ".." in Path(path).parts
            or type(digest) is not str
            or not re.fullmatch(r"[0-9a-f]{64}", digest)
        ):
            raise ClosureVerificationError("invalid source binding")
    _require_exact(
        bindings.get(PE_RELATIVE.as_posix()),
        EXPECTED_OLD_PE_SHA256,
        "historical PE binding",
    )
    _validate_manifest_structure(manifest)
    return record


def _validate_manifest_structure(manifest: dict[str, Any]) -> None:
    _require_exact(
        set(manifest), {"schema", "version", "archive", "members"}, "manifest keys"
    )
    _require_exact(
        manifest["schema"],
        "waferqeq.m4-v2-run001-failure-archive-manifest",
        "manifest schema",
    )
    _require_exact(manifest["version"], 1, "manifest version")
    _require_exact(
        manifest["archive"], EXPECTED_MANIFEST_ARCHIVE, "manifest archive ledger"
    )
    members = manifest["members"]
    if type(members) is not list or len(members) != 39:
        raise ClosureVerificationError("manifest member count differs")
    paths: list[str] = []
    for member in members:
        if type(member) is not dict or set(member) != {
            "path",
            "type",
            "mode",
            "bytes",
            "sha256",
        }:
            raise ClosureVerificationError("manifest member keys differ")
        path = member["path"]
        if (
            type(path) is not str
            or path.startswith("/")
            or ".." in Path(path).parts
            or path in paths
        ):
            raise ClosureVerificationError("unsafe or duplicate archive member path")
        paths.append(path)
        if member["type"] not in {"regular", "directory"}:
            raise ClosureVerificationError("archive member type differs")
        if type(member["mode"]) is not str or not re.fullmatch(
            r"[0-7]{4}", member["mode"]
        ):
            raise ClosureVerificationError("archive member mode differs")
        if type(member["bytes"]) is not int or member["bytes"] < 0:
            raise ClosureVerificationError("archive member byte count differs")
        if member["type"] == "regular":
            if type(member["sha256"]) is not str or not re.fullmatch(
                r"[0-9a-f]{64}", member["sha256"]
            ):
                raise ClosureVerificationError("regular member digest differs")
        elif member["sha256"] is not None or member["bytes"] != 0:
            raise ClosureVerificationError("directory member ledger differs")
    if paths != sorted(paths):
        raise ClosureVerificationError("archive members are not sorted")


def load_closure(
    closure_path: Path = ROOT / CLOSURE_RELATIVE,
    manifest_path: Path = ROOT / MANIFEST_RELATIVE,
) -> tuple[dict[str, Any], dict[str, Any]]:
    closure_payload = _regular_snapshot(
        closure_path, EXPECTED_CLOSURE_BYTES, EXPECTED_CLOSURE_SHA256
    )
    manifest_payload = _regular_snapshot(
        manifest_path, EXPECTED_MANIFEST_BYTES, EXPECTED_MANIFEST_SHA256
    )
    record = strict_json_bytes(closure_payload, "closure")
    manifest = strict_json_bytes(manifest_payload, "manifest")
    validate_closure_record(record, manifest, _amendment_2_contract())
    return record, manifest


def _member_payloads(
    archive_path: Path, manifest: dict[str, Any]
) -> dict[str, bytes]:
    archive_payload = _read_regular_once(archive_path)
    if (
        len(archive_payload) != EXPECTED_ARCHIVE_BYTES
        or _sha256(archive_payload) != EXPECTED_ARCHIVE_SHA256
    ):
        raise ClosureVerificationError("archive identity differs")
    expected = {member["path"]: member for member in manifest["members"]}
    payloads: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(archive_payload), mode="r:") as handle:
        actual_members = handle.getmembers()
        if [member.name for member in actual_members] != list(expected):
            raise ClosureVerificationError("archive member order differs")
        for member in actual_members:
            ledger = expected[member.name]
            actual_type = (
                "directory"
                if member.isdir()
                else "regular"
                if member.isfile()
                else "other"
            )
            _require_exact(actual_type, ledger["type"], "archive member type")
            if (
                format(member.mode, "04o") != ledger["mode"]
                or member.size != ledger["bytes"]
                or member.uid != 0
                or member.gid != 0
                or member.mtime != 0
            ):
                raise ClosureVerificationError(
                    "archive member metadata differs: " + member.name
                )
            if member.isfile():
                stream = handle.extractfile(member)
                if stream is None:
                    raise ClosureVerificationError(
                        "cannot read archive member: " + member.name
                    )
                payload = stream.read()
                if _sha256(payload) != ledger["sha256"]:
                    raise ClosureVerificationError(
                        "archive member digest differs: " + member.name
                    )
                payloads[member.name] = payload
    return payloads


def _parse_source_manifest(payload: bytes) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in payload.decode("utf-8").splitlines():
        digest, separator, path = line.partition("  ")
        if (
            separator != "  "
            or not re.fullmatch(r"[0-9a-f]{64}", digest)
            or not path
            or path in result
        ):
            raise ClosureVerificationError("source manifest line differs")
        result[path] = digest
    return result


def _verify_claim_and_gates(
    record: dict[str, Any], payloads: dict[str, bytes]
) -> None:
    if payloads[CLAIM_MEMBER] != EXPECTED_CLAIM_BYTES:
        raise ClosureVerificationError("claim bytes differ")
    if payloads[CLAIM_MEMBER] != payloads[CLAIM_COPY_MEMBER]:
        raise ClosureVerificationError("claim copies differ")
    if _sha256(payloads[CLAIM_MEMBER]) != record["claim"]["claim_text_sha256"]:
        raise ClosureVerificationError("claim digest cross-binding differs")
    if not (
        payloads[GATE_CLAIM_MEMBER]
        == payloads[GATE_INITIAL_MEMBER]
        == payloads[GATE_PRECOMPILE_MEMBER]
    ):
        raise ClosureVerificationError("activation gate snapshots differ")
    gate = strict_json_bytes(payloads[GATE_INITIAL_MEMBER], "activation gate")
    _require_exact(gate.get("status"), "activation-gate-passed", "gate status")
    _require_exact(gate.get("campaign_id"), "m4-v2-run-001", "gate campaign")
    _require_exact(
        gate.get("receipt_sha256"), EXPECTED_RECEIPT_SHA256, "gate receipt"
    )
    _require_exact(
        gate.get("amendment_2_sha256"),
        EXPECTED_CUSTODY["amendment_2_sha256"],
        "gate Amendment 2",
    )
    _require_exact(
        gate.get("authority", {}).get("physical_wse3_execution_authorized"),
        False,
        "gate physical WSE authority",
    )
    _require_exact(
        gate.get("execution_scope", {}).get("compile", {}).get(
            "cslc_invocations_exactly"
        ),
        1,
        "gate compiler scope",
    )
    _require_exact(
        gate.get("execution_scope", {}).get("compile", {}).get(
            "automatic_retry_authorized"
        ),
        False,
        "gate retry scope",
    )
    _require_exact(
        gate.get("custody", {}).get("qualified_source_commit"),
        EXPECTED_CUSTODY["qualified_scientific_source_commit"],
        "gate source custody",
    )


def _verify_tests_and_host(
    record: dict[str, Any], payloads: dict[str, bytes]
) -> None:
    expected_tests = record["precompile_gates"]["focused_tests"]
    if _sha256(payloads[JUNIT_MEMBER]) != expected_tests["junit_sha256"]:
        raise ClosureVerificationError("JUnit digest cross-binding differs")
    root = ET.fromstring(payloads[JUNIT_MEMBER])
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    observed = {
        "tests": sum(int(suite.attrib.get("tests", "0")) for suite in suites),
        "failures": sum(int(suite.attrib.get("failures", "0")) for suite in suites),
        "errors": sum(int(suite.attrib.get("errors", "0")) for suite in suites),
        "skipped": sum(int(suite.attrib.get("skipped", "0")) for suite in suites),
    }
    _require_exact(
        observed,
        {key: expected_tests[key] for key in observed},
        "JUnit counts",
    )
    audit_text = payloads[JUNIT_AUDIT_MEMBER].decode("utf-8")
    if (
        'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":171}'
        not in audit_text
    ):
        raise ClosureVerificationError("JUnit audit record differs")
    expected_host = record["precompile_gates"]["host_oracle"]
    if _sha256(payloads[HOST_RECORD_MEMBER]) != expected_host["record_sha256"]:
        raise ClosureVerificationError("host record digest cross-binding differs")
    host = strict_json_bytes(payloads[HOST_RECORD_MEMBER], "host record")
    _require_exact(host.get("status"), "oracle-ready", "host oracle status")
    _require_exact(
        host.get("qualification_policy"),
        {
            "cycle_values_emitted": False,
            "fresh_process_per_arm": True,
            "timer_arrays_copied": False,
            "timer_entry_points_launched": False,
            "timer_symbols_resolved": False,
        },
        "host oracle timing boundary",
    )
    _require_exact(
        host.get("schedule_fingerprint_sha256"),
        "8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3",
        "host schedule fingerprint",
    )
    _require_exact(
        host.get("arms", {}).get("packed_exact", {}).get("global_audit_sums", {}).get(
            "payload_words"
        ),
        21840,
        "P host payload",
    )
    _require_exact(
        host.get("arms", {}).get("packed_sparse", {}).get(
            "global_audit_sums", {}
        ).get("payload_words"),
        12576,
        "S host payload",
    )


def _verify_source_custody(
    record: dict[str, Any], payloads: dict[str, bytes]
) -> None:
    source_ledger = _parse_source_manifest(payloads[SOURCE_MANIFEST_MEMBER])
    for path, digest in record["source_manifest"][
        "amendment_2_source_bindings"
    ].items():
        if source_ledger.get(path) != digest:
            raise ClosureVerificationError("source manifest binding differs: " + path)
    environment = record["execution_environment"]
    expected_external = {
        (
            "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
            "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
        ): environment["sdk_sif_sha256"],
        "/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python": (
            environment["cs_python_sha256"]
        ),
        "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc": (
            environment["cslc_sha256"]
        ),
        "/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk_debug_shell": (
            environment["sdk_debug_shell_sha256"]
        ),
    }
    for path, digest in expected_external.items():
        if source_ledger.get(path) != digest:
            raise ClosureVerificationError("SDK source binding differs: " + path)
    for path, custody_key in (
        (WRAPPER_RELATIVE.as_posix(), "wrapper_sha256"),
        (
            "experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl",
            "layout_sha256",
        ),
        (PE_RELATIVE.as_posix(), "pe_sha256"),
    ):
        if source_ledger.get(path) != record["custody"][custody_key]:
            raise ClosureVerificationError("custody source binding differs: " + path)
    wrapper = _read_regular_once(ROOT / WRAPPER_RELATIVE)
    if _sha256(wrapper) != EXPECTED_CUSTODY["wrapper_sha256"]:
        raise ClosureVerificationError("frozen wrapper identity differs")
    wrapper_text = wrapper.decode("utf-8")
    if (
        wrapper_text.count("compile_argv=(") != 1
        or len(re.findall(r'run_step \\\n  "compile" \\\n', wrapper_text)) != 1
        or wrapper_text.count("compile_argv[@]") != 2
    ):
        raise ClosureVerificationError("frozen wrapper compiler step differs")


def _candidate_repair(source: bytes) -> tuple[bytes, int]:
    text = source.decode("utf-8")
    repaired: list[str] = []
    count = 0
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("//"):
            repaired.append(line)
            continue
        changed, occurrences = re.subn(r"\bpacked\b", "packed_index", line)
        repaired.append(changed)
        count += occurrences
    return "".join(repaired).encode("utf-8"), count


def _verify_candidate_repair(record: dict[str, Any]) -> None:
    source = _read_regular_once(ROOT / PE_RELATIVE)
    digest = _sha256(source)
    if digest == EXPECTED_OLD_PE_SHA256:
        if len(source) != 30728:
            raise ClosureVerificationError("old PE byte count differs")
        repaired, count = _candidate_repair(source)
        if (
            count != 12
            or len(repaired) != 30800
            or _sha256(repaired) != EXPECTED_NEW_PE_SHA256
        ):
            raise ClosureVerificationError("candidate repair derivation differs")
    elif digest == EXPECTED_NEW_PE_SHA256:
        if len(source) != 30800:
            raise ClosureVerificationError("repaired PE byte count differs")
        text = source.decode("utf-8")
        if len(re.findall(r"\bpacked_index\b", text)) != 12:
            raise ClosureVerificationError("repaired token count differs")
        normalized = re.sub(r"\bpacked_index\b", "packed", text).encode("utf-8")
        if len(normalized) != 30728 or _sha256(normalized) != EXPECTED_OLD_PE_SHA256:
            raise ClosureVerificationError("repair reverse-normalization differs")
    else:
        raise ClosureVerificationError("current PE is neither frozen nor repaired")
    _require_exact(
        record["diagnosis"]["minimal_candidate_repair"][
            "expected_repaired_pe_sha256"
        ],
        EXPECTED_NEW_PE_SHA256,
        "candidate repair digest",
    )


def _verify_compile_and_absence(payloads: dict[str, bytes]) -> None:
    compile_log = payloads[COMPILE_LOG_MEMBER]
    if _sha256(compile_log) != EXPECTED_COMPILE_LOG_SHA256:
        raise ClosureVerificationError("compile log differs")
    text = compile_log.decode("utf-8")
    if text.count("=== Beginning compilation ===") != 1:
        raise ClosureVerificationError(
            "controlled-campaign compiler marker count is not exactly one"
        )
    required = (
        "pe_m4_sparse_multicast_v2.csl:401:7: error: Unexpected character",
        "  var packed: i16 = 0;",
        "layout_m4_sparse_multicast_v2.csl:85:7: error: failed to parse program",
        "layout_m4_sparse_multicast_v2.csl:71:1: error: failed to evaluate layout",
    )
    if any(fragment not in text for fragment in required):
        raise ClosureVerificationError("compile diagnostic bytes differ")
    forbidden_suffixes = (".elf", ".npz", ".npy")
    forbidden_fragments = (
        "/retained/",
        "/timing/",
        "/aggregate/",
        "/verification/",
        "compile-audit",
        "simconfig.json",
        "sim_stats.json",
        "sim.log",
    )
    for path in payloads:
        if path.endswith(forbidden_suffixes) or any(
            fragment in path for fragment in forbidden_fragments
        ):
            raise ClosureVerificationError("unexpected downstream artifact: " + path)
        if (
            "/compiled-v2/" in path
            or "/materialization-initial/" in path
            or "/materialization-verify/" in path
            or "/qualification/packed-exact/runtime/" in path
            or "/qualification/packed-sparse/runtime/" in path
        ):
            raise ClosureVerificationError("nonempty downstream directory: " + path)


def verify_archive(
    archive_path: Path,
    closure_path: Path = ROOT / CLOSURE_RELATIVE,
    manifest_path: Path = ROOT / MANIFEST_RELATIVE,
) -> dict[str, Any]:
    record, manifest = load_closure(closure_path, manifest_path)
    payloads = _member_payloads(archive_path, manifest)
    _verify_claim_and_gates(record, payloads)
    _verify_tests_and_host(record, payloads)
    _verify_source_custody(record, payloads)
    _verify_candidate_repair(record)
    _verify_compile_and_absence(payloads)
    return {
        "schema": "waferqeq.m4-v2-run001-failure-closure-verification",
        "version": 1,
        "status": "verified-consumed-terminal-compile-syntax-failure",
        "campaign_id": "m4-v2-run-001",
        "repository_head": EXPECTED_HEAD,
        "controlled_campaign_cslc_invocations": 1,
        "invocation_count_scope": (
            "retained controlled-campaign logs plus frozen wrapper"
        ),
        "os_wait_status_observed": False,
        "compiled_tree_audit_executed": False,
        "fabric_simulator_executed": False,
        "retained_timing_executed": False,
        "physical_wse3_executed": False,
        "archive_sha256": EXPECTED_ARCHIVE_SHA256,
    }


def _require_isolated_cli() -> None:
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ClosureVerificationError(
            "CLI requires an isolated no-bytecode interpreter: python -I -B"
        )
    for name in (
        "PYTHONPATH",
        "PYTHONHOME",
        "PYTHONSTARTUP",
        "PYTHONINSPECT",
        "PYTHONUSERBASE",
    ):
        if name in os.environ:
            raise ClosureVerificationError(
                "Python injection environment variable is forbidden: " + name
            )


def main() -> int:
    _require_isolated_cli()
    parser = argparse.ArgumentParser()
    parser.add_argument("--closure", type=Path, default=ROOT / CLOSURE_RELATIVE)
    parser.add_argument("--manifest", type=Path, default=ROOT / MANIFEST_RELATIVE)
    parser.add_argument("--archive", type=Path, default=ROOT.parent / ARCHIVE_NAME)
    args = parser.parse_args()
    result = verify_archive(args.archive, args.closure, args.manifest)
    print("RESULT_JSON=" + json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
