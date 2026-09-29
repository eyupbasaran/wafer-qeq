#!/usr/bin/env python3
"""Offline verifier for Run002 attempt-003's preclaim/prewrapper failure closure."""

from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import re
import stat
import tarfile
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parent
REPO = ROOT / "wafer-qeq-m4"
CLOSURE = ROOT / "m4_run002_g16_science_attempt003_gate_e_inventory_order_failure_closure_v1.json"
STDOUT = ROOT / "m4-run002-g16-science-attempt003-stdout-v1.bin"
STDERR = ROOT / "m4-run002-g16-science-attempt003-stderr-v1.bin"
CAPTURE = ROOT / "m4-run002-g16-science-attempt003-launch-capture-v1.json"
EVIDENCE = ROOT / "m4-run002-g16-science-attempt003-evidence-v1.tar.gz"
AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt003_manual_retry_authorization_v1.json"
ATTEMPT001_CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
ATTEMPT002_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
ATTEMPT002_CLOSURE = ROOT / "m4_run002_g16_science_attempt002_missing_gate_e_archive_failure_closure_v1.json"
TEMPLATE = ROOT / "m4-run002-g16-science-attempt003-driver-v2.template.sh"
DRIVER = ROOT / "m4-run002-g16-science-attempt003-driver-v2.materialized.sh"
BUILDER = ROOT / "build-m4-run002-g16-science-attempt003-local-v1.py"
TRANSPORT_HARNESS = ROOT / "m4-run002-g16-science-attempt003-transport-v1.local-harness.py"
LAUNCHER = ROOT / "m4-run002-g16-science-attempt003-launch-once-v1.py"
LAUNCHER_HARNESS = ROOT / "m4-run002-g16-science-attempt003-launcher-v1.local-harness.py"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
WRAPPER = REPO / "experiments" / "006_cho105_sparse_wse" / "commands_m4_sparse_multicast_run002.sh"
GATE = REPO / "experiments" / "006_cho105_sparse_wse" / "m4_run002_activation_gate.py"
Q7 = REPO / "provenance" / "qualifications" / "m4_sparse_multicast_run002_preactivation_v7.json"
ACTIVE_RECEIPT = REPO / "provenance" / "protocol_freezes" / "m4_sparse_multicast_run002_activation_repair_v1.json"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
ARRAYS = DATASET / "arrays.npz"
MANIFEST = DATASET / "manifest.json"
SOURCE_EVIDENCE = DATASET / "source-evidence.npz"
GATE_E = REPO / "evidence" / "gate-e" / "campaign-v4" / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"

IDS = {
    CLOSURE: (10_929, "d16bc008f20e198c7d1f8e6d5bbe8e1764e95c1eb6044da6fd2e9a3d359a6e54"),
    STDOUT: (182, "df0451430b81a5294819bdff4349b83c8244750c9bd343c99bb0efabff0b3082"),
    STDERR: (64, "ac2ac3c7986bc93b40af419b774be6602e826f804b7c1546341cb878069fa912"),
    CAPTURE: (8_581, "98fd8f6ee1875319922c1260ac75f2da9b9d101fe15874cde2ef0e8e17fbac30"),
    AUTHORIZATION: (4_965, "b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804"),
    ATTEMPT001_CLOSURE: (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284"),
    ATTEMPT002_AUTHORIZATION: (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41"),
    ATTEMPT002_CLOSURE: (5_287, "eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32"),
    TEMPLATE: (56_058, "904178ceb08a36a7bc76b2349d9c0b5c734d86142debdb28382877431c64da9c"),
    DRIVER: (50_109_501, "6dd0e050e99f96b3687a9083b69c1cd186ae35b1c6945fbdc9421ca016046ad9"),
    BUILDER: (29_916, "6d7a9852e0db50b3d9f7aad7545982ae47948bf70c297c2448b80461c3415bae"),
    TRANSPORT_HARNESS: (16_994, "c918ad2ee5336af2c25e565b7f8949e1d2cd22bc556c4f63bddc5b2e630577c5"),
    LAUNCHER: (38_130, "740e7070dc638a4316c8ee40d96f953f11f3bdfe11add5d2f1788079b5f9450a"),
    LAUNCHER_HARNESS: (17_566, "c3711bcc482e397d7c478661c47d7460bec6a9be5bbe97b6277d94547b8c81a9"),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57"),
    WRAPPER: (121_648, "768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283"),
    GATE: (128_557, "553d4df909422c6b9099f0ab3121e8e39a09ee3095a2171ac69966a900dcc3e8"),
    Q7: (31_640, "ded182fff426f03cbd32cb2a0dffcb0b4c75c452f8955450be062e3834dd124c"),
    ACTIVE_RECEIPT: (10_035, "1b8add0aa570e02aa39a919b60687acc0d8eac86da700e83cc760ed3ffda3106"),
    ARRAYS: (1_485_578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"),
    MANIFEST: (7_098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"),
    SOURCE_EVIDENCE: (1_746_382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"),
    GATE_E: (30_082_067, "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"),
}

EXPECTED_STDOUT = (
    b"RUN002_SCIENCE_ATTEMPT003_PREFLIGHT_OK utc=2026-09-03T08:58:08Z "
    b"old_state=e0d9842bda860292d5e023cfbafa0f74e4a435bd9ddf03a2e6b4e7d8f3764867 "
    b"home_free_kib=9749764 tmp_free_kib=9749764\n"
)
EXPECTED_STDERR = b"RUN002_SCIENCE_DRIVER_ERROR: installed Gate-E inventory differs\n"
OWNER_MESSAGE = (
    "I authorize exactly one manual attempt-003, with one SSH connection and no automatic or "
    "within-attempt retry, to package the exact frozen dataset and exact frozen Gate-E archive "
    "into a fresh remote namespace and invoke the unchanged G16 Run002 wrapper once on the already "
    "authorized host, after reviewing attempt-002’s pre-claim packaging failure."
)
EXPECTED_INVENTORY = (
    "campaign-v4:d\n"
    "campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f"
)
CORRECT_C_INVENTORY = (
    "campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f\n"
    "campaign-v4:d"
)
SEMANTIC_DIGESTS = {
    "closure": "dfcc3406ea539316142d817fae0c61cbd032eb91e1651b4447f220d14d0d39d0",
    "authorization": "98ff303f369392199305aae5f9e385eba9f2489fa6d98a18f1da2112cda491a6",
    "capture": "a5df10c7d50d00c376029d8012b647dbfb3f1018f8d655a959e58a2452fc9159",
}
EXPECTED_ARGV = [
    "C:\\Windows\\System32\\OpenSSH\\ssh.exe", "-F", "NUL", "-T", "-i",
    "C:\\Users\\eyupa\\Desktop\\crbrs.pem",
    "-o", "IdentitiesOnly=yes",
    "-o", "IdentityAgent=none",
    "-o", "BatchMode=yes",
    "-o", "PasswordAuthentication=no",
    "-o", "KbdInteractiveAuthentication=no",
    "-o", "PreferredAuthentications=publickey",
    "-o", "NumberOfPasswordPrompts=0",
    "-o", "ConnectionAttempts=1",
    "-o", "ConnectTimeout=15",
    "-o", "ServerAliveInterval=30",
    "-o", "ServerAliveCountMax=6",
    "-o", "TCPKeepAlive=yes",
    "-o", "UserKnownHostsFile=\"C:/Users/eyupa/Documents/Cerebras 2/q7-attempt011-known-hosts-v1\"",
    "-o", "GlobalKnownHostsFile=NUL",
    "-o", "StrictHostKeyChecking=yes",
    "-o", "HostKeyAlgorithms=ssh-ed25519",
    "-o", "HostKeyAlias=13.60.31.131",
    "-o", "CheckHostIP=yes",
    "-o", "CanonicalizeHostname=no",
    "-o", "UpdateHostKeys=no",
    "-o", "VerifyHostKeyDNS=no",
    "-o", "ProxyCommand=none",
    "-o", "ProxyJump=none",
    "-o", "ProxyUseFdpass=no",
    "-o", "ControlMaster=no",
    "-o", "ControlPath=none",
    "-o", "ControlPersist=no",
    "-o", "ClearAllForwardings=yes",
    "-o", "ExitOnForwardFailure=yes",
    "-o", "GatewayPorts=no",
    "-o", "ForwardAgent=no",
    "-o", "ForwardX11=no",
    "-o", "ForwardX11Trusted=no",
    "-o", "Tunnel=no",
    "-o", "PermitLocalCommand=no",
    "-o", "KnownHostsCommand=none",
    "-o", "EscapeChar=none",
    "-o", "RequestTTY=no",
    "-o", "Compression=no",
    "-o", "LogLevel=ERROR",
    "ubuntu@13.60.31.131",
    "/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s",
]


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT003_FAILURE_CLOSURE_VERIFY_ERROR: {message}")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def semantic_digest(record: object) -> str:
    payload = json.dumps(
        record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return sha256(payload)


def stable_read(path: Path, expected: tuple[int, str]) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    first = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    second = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if first != second:
        fail(f"input changed while read: {path}")
    if (len(payload), sha256(payload)) != expected:
        fail(f"input identity differs: {path}")
    return payload


def strict_json(payload: bytes, label: str) -> object:
    def no_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                fail(f"duplicate JSON key in {label}: {key}")
            result[key] = value
        return result

    try:
        return json.loads(payload, object_pairs_hook=no_duplicates)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"invalid JSON ({label}): {exc}")


def value_at(record: object, *keys: str) -> object:
    value = record
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            fail(f"missing field: {'.'.join(keys)}")
        value = value[key]
    return value


def require(record: object, expected: object, *keys: str) -> None:
    observed = value_at(record, *keys)
    if type(observed) is not type(expected) or observed != expected:
        fail(f"field differs: {'.'.join(keys)}")


def require_keys(record: object, expected: set[str], *keys: str) -> None:
    observed = value_at(record, *keys) if keys else record
    if not isinstance(observed, dict) or set(observed) != expected:
        fail(f"object topology differs: {'.'.join(keys) or '<root>'}")


def find_once(payload: bytes, needle: bytes, label: str) -> int:
    if payload.count(needle) != 1:
        fail(f"{label} occurrence count differs")
    return payload.index(needle)


def audit_gate_e(payload: bytes) -> None:
    try:
        raw_tar = gzip.decompress(payload)
    except (OSError, EOFError) as exc:
        fail(f"invalid Gate-E gzip: {exc}")
    names: set[str] = set()
    files: dict[str, bytes] = {}
    directories = 0
    try:
        with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:") as archive:
            members = archive.getmembers()
            for member in members:
                name = member.name
                parts = PurePosixPath(name).parts
                if name.startswith("/") or ".." in parts or not parts or parts[0] != "m3-geometry-batching-campaign-v4" or name in names:
                    fail(f"unsafe or duplicate Gate-E member: {name}")
                names.add(name)
                if member.isdir():
                    directories += 1
                elif member.isfile():
                    stream = archive.extractfile(member)
                    if stream is None:
                        fail(f"unreadable Gate-E member: {name}")
                    data = stream.read()
                    if len(data) != member.size:
                        fail(f"short Gate-E member: {name}")
                    files[name] = data
                else:
                    fail(f"Gate-E link or exotic member: {name}")
    except (tarfile.TarError, OSError) as exc:
        fail(f"invalid Gate-E tar: {exc}")
    if (len(names), len(files), directories) != (1_676, 1_366, 310):
        fail("Gate-E member counts differ")
    manifest_name = "m3-geometry-batching-campaign-v4/ARTIFACTS.sha256"
    try:
        manifest_text = files[manifest_name].decode("utf-8")
    except (KeyError, UnicodeDecodeError) as exc:
        fail(f"invalid Gate-E ARTIFACTS manifest: {exc}")
    expected: dict[str, str] = {}
    for line in manifest_text.splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  \./(.+)", line)
        if match is None:
            fail("Gate-E ARTIFACTS line differs")
        digest, relative = match.groups()
        full = f"m3-geometry-batching-campaign-v4/{relative}"
        if full in expected or full == manifest_name:
            fail("Gate-E ARTIFACTS path differs")
        expected[full] = digest
    if set(expected) != set(files) - {manifest_name}:
        fail("Gate-E ARTIFACTS/file set differs")
    for name, expected_sha in expected.items():
        if sha256(files[name]) != expected_sha:
            fail(f"Gate-E ARTIFACTS digest differs: {name}")


def audit_embedded_payloads(template: bytes, materialized: bytes, payloads: dict[Path, bytes]) -> None:
    bindings = {
        b"__RUN002_A2_BUNDLE_BASE64__": BUNDLE,
        b"__RUN002_ATTEMPT001_FAILURE_CLOSURE_BASE64__": ATTEMPT001_CLOSURE,
        b"__RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_BASE64__": ATTEMPT002_AUTHORIZATION,
        b"__RUN002_ATTEMPT002_FAILURE_CLOSURE_BASE64__": ATTEMPT002_CLOSURE,
        b"__RUN002_ATTEMPT003_MANUAL_AUTHORIZATION_BASE64__": AUTHORIZATION,
        b"__RUN002_ATTEMPT003_ARRAYS_NPZ_BASE64__": ARRAYS,
        b"__RUN002_ATTEMPT003_MANIFEST_JSON_BASE64__": MANIFEST,
        b"__RUN002_ATTEMPT003_SOURCE_EVIDENCE_NPZ_BASE64__": SOURCE_EVIDENCE,
        b"__RUN002_ATTEMPT003_GATE_E_ARCHIVE_BASE64__": GATE_E,
    }
    lines = materialized.splitlines()
    reconstructed = materialized
    for marker, path in bindings.items():
        if materialized.count(marker) != 2:
            fail(f"embedded marker count differs: {marker.decode()}")
        closing = [index for index, line in enumerate(lines) if line == marker]
        if len(closing) != 1:
            fail(f"embedded closing marker differs: {marker.decode()}")
        index = closing[0] - 1
        encoded_lines: list[bytes] = []
        while index >= 0 and re.fullmatch(rb"[A-Za-z0-9+/=]+", lines[index]):
            encoded_lines.append(lines[index])
            index -= 1
        if not encoded_lines:
            fail(f"embedded payload is absent: {marker.decode()}")
        encoded = b"".join(reversed(encoded_lines))
        try:
            decoded = base64.b64decode(encoded, validate=True)
        except ValueError as exc:
            fail(f"embedded payload base64 differs ({marker.decode()}): {exc}")
        if decoded != payloads[path]:
            fail(f"embedded payload differs: {path.name}")
        encoded_block = b"\n".join(reversed(encoded_lines))
        placeholder = marker.replace(b"_BASE64__", b"_PAYLOAD__")
        anchor = encoded_block + b"\n" + marker
        replacement = placeholder + b"\n" + marker
        if reconstructed.count(anchor) != 1:
            fail(f"embedded reconstruction anchor differs: {marker.decode()}")
        reconstructed = reconstructed.replace(anchor, replacement, 1)
    if reconstructed != template:
        fail("reverse-materialized driver does not equal the frozen template")


def validate_closure(closure: object) -> None:
    if semantic_digest(closure) != SEMANTIC_DIGESTS["closure"]:
        fail("closure semantic record differs")
    require_keys(closure, {
        "schema", "version", "recorded_utc", "status", "attempt", "source",
        "transport_payloads", "observations", "failure", "execution_boundary",
        "remote_staging", "preservation", "local_evidence", "authority", "remediation",
    })
    for keys, expected in (
        (("schema",), "waferqeq.m4-run002-g16-science-transport-failure-closure.v1"),
        (("version",), 1),
        (("recorded_utc",), "2026-09-03T09:25:08Z"),
        (("status",), "closed-preclaim-prewrapper-inventory-assertion-failure-no-scientific-result"),
        (("attempt", "number"), 3),
        (("attempt", "endpoint"), "ubuntu@13.60.31.131"),
        (("attempt", "remote_namespace_tag"), "run002-a2-0cd4f62da6f2-science-v3"),
        (("attempt", "connection_processes_started"), 1),
        (("attempt", "manual_retry_performed"), True),
        (("attempt", "automatic_retry_performed"), False),
        (("attempt", "retry_performed_within_attempt"), False),
        (("attempt", "driver_submitted_via_communicate"), True),
        (("attempt", "remote_full_consumption_proven"), False),
        (("attempt", "ssh_exit_code"), 1),
        (("attempt", "wrapper_invocations"), 0),
        (("attempt", "wrapper_exit_code"), None),
        (("attempt", "terminal_evidence_extraction_started"), True),
        (("attempt", "terminal_evidence_extraction_completed"), False),
        (("attempt", "transport_postvalidation_completed"), False),
        (("attempt", "started_utc"), "2026-09-03T08:58:05Z"),
        (("attempt", "ended_utc"), "2026-09-03T08:58:25Z"),
        (("source", "activation_commit"), "0cd4f62da6f207b18277af65913c65fb2d396487"),
        (("source", "activation_tree"), "ecd2e9deba04e11ef018538f6400523c2d374c5a"),
        (("source", "qualification_commit"), "a18a3485c14223382222d5ec99113ce6c3ba4ae4"),
        (("source", "qualification_tree"), "8fb1da40cc98b77750ab1b65984d75d4f14fa330"),
        (("source", "governance_commit"), "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"),
        (("source", "governance_tree"), "3880bea4697b3eee88aec33a632a01f5bc4544aa"),
        (("observations", "stdout_exact"), EXPECTED_STDOUT.decode()),
        (("observations", "stderr_exact"), EXPECTED_STDERR.decode()),
        (("observations", "preflight_passed"), True),
        (("observations", "prelaunch_marker_observed"), False),
        (("observations", "terminal_evidence_frame_count"), 0),
        (("observations", "local_terminal_evidence_archive_exists"), False),
        (("failure", "class"), "transport-driver-gate-e-installed-inventory-sort-order-assertion-defect"),
        (("failure", "stage"), "after-gate-e-byte-write-before-postwrite-gate-e-identity-check-and-before-wrapper"),
        (("failure", "root_cause"), "The driver exported LC_ALL=C, sorted find output, and compared it with a directory-first literal. For the intended two-entry inventory, C byte ordering places the file line first because '/' (0x2f) precedes ':' (0x3a). The expected literal was therefore reversed."),
        (("failure", "hardcoded_expected_inventory"), EXPECTED_INVENTORY),
        (("failure", "correct_c_sorted_intended_inventory"), CORRECT_C_INVENTORY),
        (("failure", "error_alone_does_not_observe_remote_inventory"), True),
        (("failure", "not_a_missing_or_corrupt_gate_e_finding"), True),
        (("failure", "not_a_scientific_failure"), True),
        (("failure", "negative_scientific_outcome"), False),
        (("execution_boundary", "dataset_packaging_completed_and_postwrite_identity_checked"), True),
        (("execution_boundary", "gate_e_archive_created_exclusive_mode_0400_written_fsynced_and_closed"), True),
        (("execution_boundary", "gate_e_postwrite_identity_recheck_executed"), False),
        (("execution_boundary", "gate_e_tar_audit_executed"), False),
        (("execution_boundary", "bundle_verify_executed"), False),
        (("execution_boundary", "prelaunch_preserved_state_recheck_executed"), False),
        (("execution_boundary", "wrapper_counter_set_to_one"), False),
        (("execution_boundary", "wrapper_invoked"), False),
        (("execution_boundary", "activation_gate_executed"), False),
        (("execution_boundary", "machine_global_run002_claim_created_by_attempt003"), False),
        (("execution_boundary", "campaign_namespace_created_by_attempt003"), False),
        (("execution_boundary", "compiler_executed"), False),
        (("execution_boundary", "fabric_simulator_executed"), False),
        (("execution_boundary", "performance_outcome_observed"), False),
        (("execution_boundary", "chemistry_outcome_observed"), False),
        (("remote_staging", "current_remote_presence_postfailure_observed"), False),
        (("remote_staging", "partial_attempt003_namespace_must_not_be_reused"), True),
        (("remote_staging", "partial_attempt003_namespace_must_be_preserved_without_new_owner_authorization"), True),
        (("preservation", "prior_attempts_and_q7_state_sha256_before"), "e0d9842bda860292d5e023cfbafa0f74e4a435bd9ddf03a2e6b4e7d8f3764867"),
        (("preservation", "prior_state_preflight_checks_passed"), True),
        (("preservation", "prior_attempts_and_q7_state_sha256_after"), None),
        (("preservation", "prior_state_current_remote_equality_observed"), False),
        (("preservation", "no_explicit_prior_namespace_mutation_command_executed"), True),
        (("preservation", "pre_fingerprint_git_read_commands_could_have_incidental_metadata_writes"), True),
        (("preservation", "executed_postfingerprint_prefix_has_no_attempt003_attributed_write_to_prior_namespaces"), True),
        (("preservation", "executed_prefix_has_no_attempt003_attributed_write_to_global_claim_or_campaign"), True),
        (("preservation", "automatic_cleanup_performed"), False),
        (("preservation", "automatic_retry_performed"), False),
        (("authority", "transport_attempt003_authority_consumed"), True),
        (("authority", "connection_allowance_consumed"), "1/1"),
        (("authority", "wrapper_allowance_consumed"), "0/1"),
        (("authority", "one_shot_science_campaign_consumed_by_attempt003"), False),
        (("authority", "one_shot_science_campaign_status"), "unconsumed-by-attempt003"),
        (("authority", "one_shot_science_campaign_current_remote_state_observed"), False),
        (("authority", "unused_attempt003_wrapper_allowance_reusable"), False),
        (("authority", "automatic_retry_authorized"), False),
        (("authority", "retry_within_attempt_authorized"), False),
        (("authority", "subsequent_manual_retry_authorized"), False),
        (("authority", "cleanup_authorized"), False),
        (("authority", "next_network_action_requires_explicit_owner_instruction_after_review_of_this_failure"), True),
        (("remediation", "remote_action_performed_as_part_of_closure"), False),
    ):
        require(closure, expected, *keys)

    source_map = {
        "bundle": BUNDLE,
        "wrapper": WRAPPER,
        "activation_gate": GATE,
        "driver_template": TEMPLATE,
        "materialized_driver": DRIVER,
        "launcher": LAUNCHER,
        "manual_retry_authorization": AUTHORIZATION,
    }
    source_paths = {
        "bundle": "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle",
        "wrapper": "wafer-qeq-m4/experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        "activation_gate": "wafer-qeq-m4/experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        "driver_template": TEMPLATE.name,
        "materialized_driver": DRIVER.name,
        "launcher": LAUNCHER.name,
        "manual_retry_authorization": AUTHORIZATION.name,
    }
    for name, path in source_map.items():
        require(closure, source_paths[name], "source", name, "path")
        require(closure, IDS[path][0], "source", name, "bytes")
        require(closure, IDS[path][1], "source", name, "sha256")

    local_map = {"stdout": STDOUT, "stderr": STDERR, "capture": CAPTURE}
    for name, path in local_map.items():
        require(closure, path.name, "local_evidence", name, "path")
        require(closure, IDS[path][0], "local_evidence", name, "bytes")
        require(closure, IDS[path][1], "local_evidence", name, "sha256")
    require(closure, EVIDENCE.name, "local_evidence", "curated_terminal_evidence", "path")
    require(closure, False, "local_evidence", "curated_terminal_evidence", "exists")

    expected_dataset = [
        ("wafer-qeq-m4/data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz", ARRAYS),
        ("wafer-qeq-m4/data/generated/lammps-reaxff-cho105-exact-v1/manifest.json", MANIFEST),
        ("wafer-qeq-m4/data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz", SOURCE_EVIDENCE),
    ]
    observed_dataset = value_at(closure, "transport_payloads", "dataset")
    if not isinstance(observed_dataset, list) or len(observed_dataset) != 3:
        fail("dataset closure topology differs")
    for record, (relative, path) in zip(observed_dataset, expected_dataset):
        if record != {"path": relative, "bytes": IDS[path][0], "sha256": IDS[path][1]}:
            fail(f"dataset closure record differs: {relative}")
    require(closure, IDS[GATE_E][0], "transport_payloads", "gate_e_archive", "bytes")
    require(closure, IDS[GATE_E][1], "transport_payloads", "gate_e_archive", "sha256")
    require(closure, "wafer-qeq-m4/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz", "transport_payloads", "gate_e_archive", "path")
    require(closure, 1_676, "transport_payloads", "gate_e_archive", "frozen_tar_member_count")
    require(closure, 1_366, "transport_payloads", "gate_e_archive", "frozen_tar_file_count")
    require(closure, 310, "transport_payloads", "gate_e_archive", "frozen_tar_directory_count")
    require(closure, 4, "transport_payloads", "checkout_external_files_exactly")

    false_boundary_fields = {
        "gate_e_postwrite_identity_recheck_executed", "gate_e_git_ignore_check_executed",
        "gate_e_tar_audit_executed", "bundle_verify_executed",
        "prelaunch_preserved_state_recheck_executed", "prelaunch_process_census_executed",
        "wrapper_counter_set_to_one", "wrapper_invoked", "activation_gate_executed",
        "preclaim_focused_suite_executed", "machine_global_run002_claim_created_by_attempt003",
        "campaign_namespace_created_by_attempt003", "compiler_executed", "materialization_executed",
        "fabric_simulator_executed", "qualification_executed", "retained_timing_executed",
        "performance_outcome_observed", "chemistry_outcome_observed",
    }
    for field in false_boundary_fields:
        require(closure, False, "execution_boundary", field)
    for field in {
        "dataset_packaging_completed_and_postwrite_identity_checked",
        "dataset_git_ignore_and_clean_worktree_checks_completed",
        "gate_e_parent_directories_created_and_metadata_checked",
        "gate_e_embedded_payload_identity_checked_before_write",
        "gate_e_archive_created_exclusive_mode_0400_written_fsynced_and_closed",
    }:
        require(closure, True, "execution_boundary", field)

    selected_paths = [
        "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v3-package",
        "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v3-package/wafer-qeq-m4-a2-0cd4f62da6f2.bundle",
        "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v3-scratch",
        "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v3",
        "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v3/data/generated/lammps-reaxff-cho105-exact-v1",
        "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v3/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz",
    ]
    require(closure, selected_paths, "remote_staging", "selected_paths_created_by_executed_driver_prefix")
    require(closure, False, "remote_staging", "selected_path_list_is_exhaustive")
    require(closure, True, "remote_staging", "expected_to_remain_because_no_cleanup_path_ran")
    require(closure, "The remote driver exited before its terminal-evidence builder and emitted no evidence frame.", "local_evidence", "curated_terminal_evidence", "reason")
    require(closure, "Reverse the two expected Gate-E inventory lines, or replace the ordering-sensitive string equality with an exact order-independent set comparison.", "remediation", "minimum_code_correction")
    require(closure, "Execute the exact intended two-entry inventory through the same find -printf and LC_ALL=C sort semantics and assert the comparator accepts it.", "remediation", "required_offline_regression")


def validate_authorization(record: object) -> None:
    if semantic_digest(record) != SEMANTIC_DIGESTS["authorization"]:
        fail("authorization semantic record differs")
    for keys, expected in (
        (("schema",), "waferqeq.m4-run002-manual-transport-retry-authorization.v1"),
        (("version",), 1),
        (("status",), "owner-manual-retry-authorized"),
        (("attempt",), 3),
        (("source", "user_message"), OWNER_MESSAGE),
        (("endpoint", "user"), "ubuntu"),
        (("endpoint", "public_ipv4"), "13.60.31.131"),
        (("endpoint", "private_ipv4"), "172.31.47.234"),
        (("authorized_remote_namespace_tag",), "run002-a2-0cd4f62da6f2-science-v3"),
        (("connection_attempts_exactly",), 1),
        (("wrapper_invocations_maximum",), 1),
        (("invoke_once_if_remote_prelaunch_checks_pass",), True),
        (("automatic_retry_authorized",), False),
        (("retry_within_attempt_authorized",), False),
        (("subsequent_manual_retry_authorized",), False),
        (("scope_expansion_authorized",), False),
        (("physical_wse3_execution_authorized",), False),
        (("fresh_remote_namespace_required",), True),
        (("preserve_attempt001_unchanged",), True),
        (("preserve_attempt002_unchanged",), True),
        (("attempt002_transport_authority_consumed_before_attempt",), True),
        (("attempt003_transport_authority_newly_authorized",), True),
        (("one_shot_science_campaign_unconsumed_before_attempt",), True),
        (("manual_retry_authorized",), True),
        (("science_campaigns_maximum",), 1),
        (("newly_authorized_science_campaigns",), 0),
        (("automatic_cleanup_authorized",), False),
        (("new_owner_instruction_required_after_any_failure",), True),
    ):
        require(record, expected, *keys)


def validate_capture(record: object) -> None:
    if semantic_digest(record) != SEMANTIC_DIGESTS["capture"]:
        fail("capture semantic record differs")
    for keys, expected in (
        (("schema",), "waferqeq.m4-run002-g16-science-attempt003-launch-capture.v1"),
        (("version",), 1),
        (("status",), "ssh-process-completed"),
        (("transport_attempt",), 3),
        (("manual_retry_performed",), True),
        (("automatic_retry_performed",), False),
        (("retry_performed_within_attempt",), False),
        (("retry_performed",), False),
        (("connection_processes_started",), 1),
        (("attempt003_transport_authority_consumed",), True),
        (("exit_code",), 1),
        (("started_utc",), "2026-09-03T08:58:05Z"),
        (("ended_utc",), "2026-09-03T08:58:25Z"),
        (("launcher_exception",), None),
        (("process_still_running_after_exception_wait",), False),
        (("stdin", "bytes"), IDS[DRIVER][0]),
        (("stdin", "sha256"), IDS[DRIVER][1]),
        (("stdin", "submitted_via_communicate"), True),
        (("stdin", "remote_full_consumption_proven"), False),
        (("stdout", "bytes"), IDS[STDOUT][0]),
        (("stdout", "sha256"), IDS[STDOUT][1]),
        (("stderr", "bytes"), IDS[STDERR][0]),
        (("stderr", "sha256"), IDS[STDERR][1]),
        (("authorization_chain", "attempt003_authorization_sha256"), IDS[AUTHORIZATION][1]),
        (("authorization_chain", "attempt002_failure_closure_sha256"), IDS[ATTEMPT002_CLOSURE][1]),
    ):
        require(record, expected, *keys)
    elapsed = value_at(record, "elapsed_seconds")
    if type(elapsed) is not float or not (19.0 < elapsed < 21.0):
        fail("capture elapsed time differs")
    argv = value_at(record, "argv")
    if argv != EXPECTED_ARGV:
        fail("exact SSH argv differs")
    input_ids = value_at(record, "input_identities")
    if not isinstance(input_ids, dict):
        fail("capture input identities differ")
    for path in (ARRAYS, MANIFEST, SOURCE_EVIDENCE, GATE_E, DRIVER, TEMPLATE, BUILDER, TRANSPORT_HARNESS,
                 WRAPPER, GATE, Q7, ACTIVE_RECEIPT, BUNDLE, AUTHORIZATION, ATTEMPT001_CLOSURE,
                 ATTEMPT002_AUTHORIZATION, ATTEMPT002_CLOSURE):
        entry = input_ids.get(path.name)
        if not isinstance(entry, dict) or entry.get("bytes") != IDS[path][0] or entry.get("sha256") != IDS[path][1]:
            fail(f"captured input identity differs: {path.name}")


def validate_driver_logic(template: bytes, materialized: bytes, launcher: bytes) -> None:
    snippets = [
        b"set -Eeuo pipefail",
        b"readonly LC_ALL='C'",
        (
            b"for path in \"${PACKAGE}\" \"${BUNDLE}\" \"${ROOT}\" \"${SCRATCH}\" \"${TERMINAL_ARCHIVE}\" "
            b"\"${TERMINAL_ARCHIVE_FALLBACK}\" \"${CAMPAIGN}\" \"${CLAIM}\" \"${CANONICAL_OLD_RESULTS}\"; do\n"
            b"  assert_absent \"${path}\"\n"
            b"done"
        ),
        b"RUN002_SCIENCE_ATTEMPT003_PREFLIGHT_OK",
        b"# First write in the new science namespace.",
        b"/usr/bin/base64 --decode <<'__RUN002_ATTEMPT003_ARRAYS_NPZ_BASE64__'",
        b"assert_file_identity \"${ROOT}/${DATASET_REL}/source-evidence.npz\"",
        b"/usr/bin/base64 --decode <<'__RUN002_ATTEMPT003_GATE_E_ARCHIVE_BASE64__'",
        b"installed Gate-E inventory differs",
        b"assert_file_identity \"${ROOT}/${GATE_E_REL}\"",
        b"gate-e-tar-audit.txt",
        b"bundle verify",
        b"RUN002_SCIENCE_ATTEMPT003_PRELAUNCH_OK",
        b"WRAPPER_INVOCATIONS='1'",
        b"/usr/bin/bash --noprofile --norc \"${ROOT}/${WRAPPER_REL}\" </dev/null",
    ]
    positions = [find_once(template, snippet, snippet.decode("utf-8", "replace")) for snippet in snippets]
    if positions != sorted(positions):
        fail("driver execution chronology differs")
    guard = (
        b"[[ \"$(/usr/bin/find \"${ROOT}/evidence/gate-e\" -mindepth 1 -printf '%P:%y\n"
        b"' | /usr/bin/sort)\" == $'campaign-v4:d\n"
        b"campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f' ]] || die 'installed Gate-E inventory differs'"
    )
    guard_at = find_once(template, guard, "exact defective Gate-E inventory guard")
    if materialized.count(guard) != 1:
        fail("materialized driver Gate-E inventory guard differs")
    if materialized.index(guard) >= materialized.index(b"WRAPPER_INVOCATIONS='1'"):
        fail("materialized driver wrapper chronology differs")
    if guard_at >= positions[-2]:
        fail("template guard/prelaunch chronology differs")
    for candidate, label in ((template, "template"), (materialized, "materialized driver")):
        candidate_guard = candidate.index(guard)
        prefix = candidate[:candidate_guard]
        if prefix.count(b"${CLAIM}") != 1 or prefix.count(b"${CAMPAIGN}") != 1:
            fail(f"{label} pre-guard claim/campaign reference surface differs")
        if prefix.count(b"/home/ubuntu/.waferqeq-m4-v2-run-002.claim") != 1:
            fail(f"{label} pre-guard global-claim literal surface differs")
        if prefix.count(b"${WRAPPER_REL}") != 0 or prefix.count(b"bash --noprofile") != 0:
            fail(f"{label} has a pre-guard wrapper execution surface")
        if prefix.count(b"/bin/bash") != 1 or prefix.count(b"touch ") != 0:
            fail(f"{label} pre-guard shell/write-command surface differs")
    entries = [
        "campaign-v4:d",
        "campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f",
    ]
    observed_c_sort = "\n".join(sorted(entries, key=lambda value: value.encode("utf-8")))
    if not (ord("/") == 0x2F < 0x3A == ord(":")):
        fail("ASCII byte-order premise differs")
    if observed_c_sort != CORRECT_C_INVENTORY or observed_c_sort == EXPECTED_INVENTORY:
        fail("C-byte inventory-order diagnosis does not reproduce")
    if launcher.count(b"subprocess.Popen(") != 1 or launcher.count(b"process.communicate(input=driver)") != 1:
        fail("launcher single-process/single-communicate structure differs")
    launcher_steps = [
        find_once(launcher, b"publish(CAPTURE, capture)", "launcher capture publication"),
        find_once(launcher, b"evidence, wrapper_status, transport_status = extract_evidence(stdout)", "launcher evidence extraction"),
        find_once(launcher, b"publish(EVIDENCE, evidence)", "launcher evidence publication"),
    ]
    if launcher_steps != sorted(launcher_steps):
        fail("launcher postprocess chronology differs")
    find_once(
        launcher,
        b'fail(f"terminal evidence frame count differs: {len(matches)}")',
        "launcher zero-frame failure",
    )


def main() -> None:
    payloads = {path: stable_read(path, identity) for path, identity in IDS.items()}
    if EVIDENCE.exists() or EVIDENCE.is_symlink():
        fail("unexpected local attempt003 terminal-evidence archive exists")
    if payloads[STDOUT] != EXPECTED_STDOUT:
        fail("stdout differs")
    if payloads[STDERR] != EXPECTED_STDERR:
        fail("stderr differs")
    if b"PRELAUNCH_OK" in payloads[STDOUT] or b"RUN002_TRANSPORT_COMPLETE" in payloads[STDOUT]:
        fail("unexpected prelaunch or completion marker exists")

    closure = strict_json(payloads[CLOSURE], "closure")
    authorization = strict_json(payloads[AUTHORIZATION], "attempt003 authorization")
    capture = strict_json(payloads[CAPTURE], "attempt003 launch capture")
    validate_closure(closure)
    validate_authorization(authorization)
    validate_capture(capture)
    validate_driver_logic(payloads[TEMPLATE], payloads[DRIVER], payloads[LAUNCHER])
    audit_embedded_payloads(payloads[TEMPLATE], payloads[DRIVER], payloads)
    audit_gate_e(payloads[GATE_E])

    print("RUN002_ATTEMPT003_FAILURE_CLOSURE_VERIFY_PASS")
    print(f"closure_bytes={IDS[CLOSURE][0]} closure_sha256={IDS[CLOSURE][1]}")
    print("ssh_connections=1 attempt003_transport_authority=consumed wrapper_invocations=0 campaign_consumed_by_attempt003=false")
    print("current_science_campaign_state=not-observed-postfailure unused_attempt003_wrapper_allowance_reusable=false")
    print("failure_stage=preclaim-prewrapper cause=deterministic-gate-e-inventory-c-sort-expectation-inversion")
    print("remote_postfailure_state=not_observed no_network_or_process_actions_performed=true")


if __name__ == "__main__":
    main()
