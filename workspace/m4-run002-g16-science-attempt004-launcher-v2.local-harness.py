#!/usr/bin/env python3
"""Offline adversarial audit for the corrected-receipt attempt-004 launcher."""

from __future__ import annotations

import ast
import json
import stat
import types
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BUILDER = ROOT / "build-m4-run002-g16-science-attempt004-launcher-local-v2.py"
LEGACY_HARNESS = ROOT / "m4-run002-g16-science-attempt004-launcher-v1.local-harness.py"
LAUNCHER = ROOT / "m4-run002-g16-science-attempt004-launch-once-v2.py"
EXPECTED_BUILDER = (22_399, "b36e23486b9167837ad36d57e18c9ec49e61e64bbc8959f2dcc92657f2764c97")
EXPECTED_LEGACY_HARNESS = (35_915, "02abb89fd40e74ff7afcc13b09a2afe20460444eec0403f4955df552a81df5e4")
EXPECTED_LAUNCHER = (53_919, "60a5cbc184d80ae4da0da00066fd5f19c1588a7eb3dc8e21a606ed267edfcf11")

EXPECTED_PRIMARY_STATUS_KEYS = {
    "schema", "version", "wrapper_exit_status", "transport_postvalidation_status",
    "preflight_utc", "wrapper_started_utc", "wrapper_ended_utc", "endpoint",
    "repository", "bundle", "preserved_qualification_state", "one_connection",
    "connections_this_attempt", "transport_attempt", "manual_retry_performed",
    "attempt004_transport_authority_consumed", "prior_attempt_number",
    "prior_attempt_driver_exit_status", "prior_attempt_wrapper_invocations",
    "prior_attempt_wrapper_exit_status", "prior_attempt_preclaim", "attempt001_preclaim",
    "attempt002_preclaim", "attempt003_preclaim_preparation_failure",
    "attempt003_transport_authority_consumed", "unused_attempt003_wrapper_allowance_reusable",
    "automatic_retry_performed", "retry_performed_within_attempt", "retry_performed",
    "campaign_namespace_preserved_remote", "full_campaign_preserved_remote",
    "campaign_path", "selection_policy",
}


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_SCIENCE_ATTEMPT004_LAUNCHER_V2_HARNESS_ERROR: {message}")


def digest(payload: bytes) -> str:
    return __import__("hashlib").sha256(payload).hexdigest()


def stable_read(path: Path, expected: tuple[int, str]) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    left = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    right = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if left != right or (len(payload), digest(payload)) != expected:
        fail(f"input identity/stability differs: {path}")
    return payload


def load_module(name: str, path: Path, payload: bytes):
    compile(payload, str(path), "exec")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = None
    exec(compile(payload, str(path), "exec"), module.__dict__)
    return module


def expect_failure(function, *args) -> None:
    try:
        function(*args)
    except SystemExit:
        return
    fail("adversarial mutation was accepted")


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def derive_candidate(builder):
    source = builder.stable_read(builder.SOURCE_LAUNCHER, builder.SOURCE_LAUNCHER_ID)
    transport_builder = builder.stable_read(builder.TRANSPORT_BUILDER, builder.TRANSPORT_BUILDER_ID)
    builder.stable_read(builder.TRANSPORT_HARNESS, builder.TRANSPORT_HARNESS_ID)
    builder.stable_read(builder.AUTHORIZATION_BUILDER, builder.AUTHORIZATION_BUILDER_ID)
    builder.stable_read(builder.FLAWED_AUTHORIZATION, builder.FLAWED_AUTHORIZATION_ID)
    builder.stable_read(builder.AUTHORIZATION, builder.AUTHORIZATION_ID)
    template, driver = builder.derive_transport(transport_builder)
    legacy_payload = builder.stable_read(builder.LEGACY_DRAFT_BUILDER, builder.LEGACY_DRAFT_BUILDER_ID)
    legacy = builder.load_module("_obsolete_attempt004_launcher_builder_for_v2_harness", builder.LEGACY_DRAFT_BUILDER, legacy_payload)
    candidate = builder.corrected_launcher(legacy, source)
    builder.audit_candidate(legacy, candidate)
    return candidate, template, driver


def static_independent_checks(payload: bytes) -> str:
    tree = ast.parse(payload, filename=str(LAUNCHER))
    text = payload.decode("utf-8")
    popen: list[ast.Call] = []
    communicate: list[ast.Call] = []
    forbidden_process: list[ast.Call] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "subprocess":
            if fn.attr == "Popen":
                popen.append(node)
            else:
                forbidden_process.append(node)
        if isinstance(fn, ast.Attribute) and fn.attr == "communicate":
            communicate.append(node)
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "os" and fn.attr in {"system", "popen", "spawnl", "spawnv", "execv", "execve"}:
            forbidden_process.append(node)
    if len(popen) != 1 or len(communicate) != 1 or forbidden_process:
        fail("one-Popen/one-communicate process cardinality differs")
    shell = [keyword.value for keyword in popen[0].keywords if keyword.arg == "shell"]
    if len(shell) != 1 or not isinstance(shell[0], ast.Constant) or shell[0].value is not False:
        fail("Popen shell=False contract differs")
    call = communicate[0]
    if not isinstance(call.func, ast.Attribute) or not isinstance(call.func.value, ast.Name) or call.func.value.id != "process":
        fail("communicate receiver differs")
    if len(call.keywords) != 1 or call.keywords[0].arg != "input" or not isinstance(call.keywords[0].value, ast.Name) or call.keywords[0].value.id != "driver":
        fail("communicate(input=driver) contract differs")
    chronology = (
        'if args.mode == "Audit":',
        'stdout_handle = RAW_STDOUT.open("xb")',
        'stderr_handle = RAW_STDERR.open("xb")',
        "process = subprocess.Popen(",
        "process.communicate(input=driver)",
        "stdout = stable_read(RAW_STDOUT)",
        "stderr = stable_read(RAW_STDERR)",
        "publish(CAPTURE, capture)",
        "evidence, wrapper_status, transport_status = extract_evidence(stdout)",
        "publish(EVIDENCE, evidence)",
        "evidence_report = validate_evidence(evidence, wrapper_status, transport_status)",
        "if not transport_completed(stdout):",
        "if exit_code != expected_exit:",
    )
    try:
        positions = [text.index(token) for token in chronology]
    except ValueError as exc:
        fail(f"launcher chronology token absent: {exc}")
    if positions != sorted(positions):
        fail("raw/capture/evidence/decision chronology differs")
    if "timeout=" in text or "for attempt in" in text.lower() or "while True" in text:
        fail("timeout/retry construct present")
    for name in ("socket", "requests", "urllib", "paramiko", "fabric", "scp", "rsync"):
        for node in tree.body:
            if isinstance(node, ast.Import) and any(alias.name.split(".")[0] == name for alias in node.names):
                fail(f"alternate network/transport import present: {name}")
            if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == name:
                fail(f"alternate network/transport import present: {name}")
    return text


def main() -> None:
    builder_payload = stable_read(BUILDER, EXPECTED_BUILDER)
    legacy_harness_payload = stable_read(LEGACY_HARNESS, EXPECTED_LEGACY_HARNESS)
    builder = load_module("_attempt004_launcher_v2_builder", BUILDER, builder_payload)
    helpers = load_module("_obsolete_attempt004_launcher_harness_helpers", LEGACY_HARNESS, legacy_harness_payload)
    candidate, template, driver = derive_candidate(builder)
    if (len(candidate), digest(candidate)) != EXPECTED_LAUNCHER:
        fail("in-memory launcher candidate identity differs")
    if LAUNCHER.exists() or LAUNCHER.is_symlink():
        stable_read(LAUNCHER, EXPECTED_LAUNCHER)
    text = static_independent_checks(candidate)
    helpers.static_launcher_audit(candidate)
    module = load_module("_run002_attempt004_launcher_v2", LAUNCHER, candidate)

    if module.PRIMARY_STATUS_KEYS != EXPECTED_PRIMARY_STATUS_KEYS or len(module.PRIMARY_STATUS_KEYS) != 33:
        fail("primary status topology is not exactly 33 keys")
    if module.FALLBACK_STATUS_KEYS != EXPECTED_PRIMARY_STATUS_KEYS | {"primary_archive_builder_exit_status"} or len(module.FALLBACK_STATUS_KEYS) != 34:
        fail("fallback status topology is not exactly primary plus one key")
    if module.EXPECTED_CAMPAIGN != "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v4/results/m4-v2-run-002":
        fail("fresh v4 campaign namespace differs")
    if module.INPUTS[module.DRIVER][:2] != builder.TRANSPORT_DRIVER_ID or module.INPUTS[module.TEMPLATE][:2] != builder.TRANSPORT_TEMPLATE_ID:
        fail("candidate transport pins differ")
    if module.INPUTS[module.GENERATOR][:2] != builder.TRANSPORT_BUILDER_ID or module.INPUTS[module.TRANSPORT_HARNESS][:2] != builder.TRANSPORT_HARNESS_ID:
        fail("candidate transport builder/harness pins differ")
    if module.INPUTS[module.ATTEMPT004_FLAWED_AUTHORIZATION][:2] != builder.FLAWED_AUTHORIZATION_ID:
        fail("candidate superseded receipt pin differs")
    if module.INPUTS[module.ATTEMPT004_AUTHORIZATION_BUILDER][:2] != builder.AUTHORIZATION_BUILDER_ID:
        fail("candidate receipt-builder pin differs")
    if module.INPUTS[module.ATTEMPT004_AUTHORIZATION][:2] != builder.AUTHORIZATION_ID:
        fail("candidate corrected receipt pin differs")
    if driver.count(b"readonly TAG='run002-a2-0cd4f62da6f2-science-v4'") != 1:
        fail("transport namespace cardinality differs")
    if driver.count(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null') != 1:
        fail("transport wrapper invocation cardinality differs")

    argv = module.ssh_argv()
    if argv[0] != r"C:\Windows\System32\OpenSSH\ssh.exe" or argv.count("ubuntu@13.60.31.131") != 1 or argv[-1] != module.REMOTE_COMMAND:
        fail("SSH executable/endpoint/remote command differs")
    ssh_options = (
        "ConnectionAttempts=1", "ConnectTimeout=15", "ServerAliveInterval=30", "ServerAliveCountMax=6",
        "StrictHostKeyChecking=yes", "HostKeyAlgorithms=ssh-ed25519", "HostKeyAlias=13.60.31.131",
        "CheckHostIP=yes", "BatchMode=yes", "IdentityAgent=none", "PasswordAuthentication=no",
        "ProxyCommand=none", "ProxyJump=none", "ControlMaster=no", "ControlPath=none",
        "ControlPersist=no", "ClearAllForwardings=yes", "ForwardAgent=no", "ForwardX11=no",
        "Tunnel=no", "PermitLocalCommand=no", "RequestTTY=no", "EscapeChar=none",
    )
    for option in ssh_options:
        if argv.count(option) != 1:
            fail(f"required unique SSH option absent: {option}")

    corrected = module.ATTEMPT004_AUTHORIZATION.read_bytes()
    superseded = module.ATTEMPT004_FLAWED_AUTHORIZATION.read_bytes()
    module.validate_authorization(corrected, superseded)
    corrected_record = json.loads(corrected)
    if corrected_record["source"].get("user_message_trailing_ascii_spaces") != 2:
        fail("corrected receipt trailing-space custody differs")
    if len(module.OWNER_MESSAGE) != 705 or len(module.OWNER_MESSAGE.encode("utf-8")) != 707 or not module.OWNER_MESSAGE.endswith("  "):
        fail("candidate exact owner-message boundary differs")
    for key, bad in (
        ("version", True), ("attempt", 3), ("connection_attempts_exactly", 2),
        ("wrapper_invocations_maximum", 2), ("attempt003_transport_authority_consumed_before_attempt", False),
        ("unused_attempt003_wrapper_allowance_reusable", True),
        ("attempt004_transport_authority_newly_authorized", False),
        ("automatic_retry_authorized", True), ("retry_within_attempt_authorized", True),
        ("physical_wse3_execution_authorized", True),
    ):
        mutated = dict(corrected_record)
        mutated[key] = bad
        expect_failure(module.validate_authorization, json_bytes(mutated), superseded)
    superseded_record = json.loads(superseded)
    superseded_record["connection_attempts_exactly"] = 2
    expect_failure(module.validate_authorization, corrected, json_bytes(superseded_record))
    expect_failure(module.validate_authorization, corrected.replace(b'{', b'{"schema":"duplicate",', 1), superseded)

    failed = helpers.failure_archive(module)
    succeeded = helpers.success_archive(module)
    fallback = helpers.fallback_archive(module)
    failure_report = module.validate_evidence(failed, 2, 0)
    success_report = module.validate_evidence(succeeded, 0, 0)
    fallback_report = module.validate_evidence(fallback, 0, 99)
    if failure_report.get("inventory_entries") != 0 or success_report.get("inventory_entries") != 19 or fallback_report.get("inventory_entries") != 0:
        fail("failure/success/fallback inventory reports differ")
    if len(failure_report.get("status", {})) != 33 or len(fallback_report.get("status", {})) != 34:
        fail("failure/fallback status reports differ")

    bad_status: dict[str, object] = {
        "schema": "wrong", "version": True, "wrapper_exit_status": 0,
        "transport_postvalidation_status": 1, "preflight_utc": "2026-09-05T00:00:00Z",
        "wrapper_started_utc": 1, "wrapper_ended_utc": "bad", "endpoint": {},
        "repository": {}, "bundle": {},
        "preserved_qualification_state": {"before_sha256": "a" * 64, "after_sha256": "b" * 64, "unchanged": True},
        "one_connection": False, "connections_this_attempt": 2, "transport_attempt": 3,
        "manual_retry_performed": False, "attempt004_transport_authority_consumed": False,
        "prior_attempt_number": 2, "prior_attempt_driver_exit_status": 0,
        "prior_attempt_wrapper_invocations": 1, "prior_attempt_wrapper_exit_status": 0,
        "prior_attempt_preclaim": False, "attempt001_preclaim": False,
        "attempt002_preclaim": False, "attempt003_preclaim_preparation_failure": False,
        "attempt003_transport_authority_consumed": False,
        "unused_attempt003_wrapper_allowance_reusable": True,
        "automatic_retry_performed": True, "retry_performed_within_attempt": True,
        "retry_performed": True, "campaign_namespace_preserved_remote": 1,
        "full_campaign_preserved_remote": 1, "campaign_path": module.EXPECTED_CAMPAIGN + "-wrong",
        "selection_policy": "wrong",
    }
    if set(bad_status) != EXPECTED_PRIMARY_STATUS_KEYS:
        fail("status mutation coverage differs")
    for key in sorted(EXPECTED_PRIMARY_STATUS_KEYS):
        expect_failure(
            module.validate_evidence,
            helpers.failure_archive(module, status_mutator=lambda value, key=key: value.pop(key)), 2, 0,
        )
        expect_failure(
            module.validate_evidence,
            helpers.failure_archive(module, status_mutator=helpers.mutate_status_key(key, bad_status[key])), 2, 0,
        )
    expect_failure(
        module.validate_evidence,
        helpers.failure_archive(module, status_mutator=helpers.mutate_status_key("unexpected", True)), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        helpers.fallback_archive(module, status_mutator=lambda value: value.pop("primary_archive_builder_exit_status")), 0, 99,
    )
    expect_failure(
        module.validate_evidence,
        helpers.fallback_archive(module, status_mutator=helpers.mutate_status_key("primary_archive_builder_exit_status", 0)), 0, 99,
    )
    expect_failure(module.validate_evidence, failed, True, 0)
    expect_failure(module.validate_evidence, failed, 2, False)

    authorities = helpers.authority_members(module)
    if len(authorities) != 6 or "transport/manual-retry-authorization.json" not in authorities:
        fail("exact six-member authority fixture differs")
    if authorities["transport/manual-retry-authorization.json"] != corrected:
        fail("terminal authority generic path is not corrected v2 receipt")
    if superseded in authorities.values():
        fail("superseded receipt leaked into terminal authority members")
    for name in sorted(authorities):
        expect_failure(
            module.validate_evidence,
            helpers.failure_archive(module, member_mutator=lambda members, name=name: members.__setitem__(name, members[name] + b" ")), 2, 0,
        )
    expect_failure(
        module.validate_evidence,
        helpers.failure_archive(module, member_mutator=helpers.set_member("transport/attempt005-manual-retry-authorization.json", corrected)), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        helpers.failure_archive(module, member_mutator=lambda members: members.pop("transport/attempt003-failure-closure.json")), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        helpers.failure_archive(module, member_mutator=helpers.set_member("transport/gate-e-tar-audit.txt", b"gate_e_tar_audit=fail\n")), 2, 0,
    )

    preflight_bad = {
        "old_state_before": "b" * 64,
        "attempt002_failure_closure_sha256": "0" * 64,
        "attempt003_authorization_sha256": "0" * 64,
        "attempt003_failure_closure_sha256": "0" * 64,
        "attempt004_authorization_sha256": "0" * 64,
        "gate_e_bytes": "1", "gate_e_sha256": "0" * 64,
        "bundle_bytes": "1", "bundle_sha256": "0" * 64,
    }
    for key, bad in preflight_bad.items():
        lines = helpers.preflight_bytes(module).decode().splitlines()
        changed = "\n".join(f"{key}={bad}" if line.startswith(key + "=") else line for line in lines) + "\n"
        expect_failure(
            module.validate_evidence,
            helpers.failure_archive(module, member_mutator=helpers.set_member("transport/transport-preflight.txt", changed.encode())), 2, 0,
        )
    for bad_wrapper in (
        b"wrapper_exit_status=2\nwrapper_invocations=0\n",
        b"wrapper_exit_status=0\nwrapper_invocations=1\n",
        b"wrapper_exit_status=2\nwrapper_exit_status=2\nwrapper_invocations=1\n",
        b"wrapper_exit_status=two\nwrapper_invocations=1\n",
    ):
        expect_failure(
            module.validate_evidence,
            helpers.failure_archive(module, member_mutator=helpers.set_member("transport/wrapper-status.txt", bad_wrapper)), 2, 0,
        )

    required_campaign = {
        "result.json", "verification.json", "qualification/result.json",
        "qualification/verification.json", "records/m4-compiled-v2-audit.json", "records/host-record.json",
    }
    for arm in (
        "qualification/packed-exact", "qualification/packed-sparse",
        "retained/pair-a-packed-exact", "retained/pair-a-packed-sparse",
        "retained/pair-b-packed-sparse", "retained/pair-b-packed-exact",
    ):
        required_campaign.add(f"{arm}/capture.npz")
        required_campaign.add(f"{arm}/child.json")
    for name in sorted(required_campaign):
        expect_failure(module.validate_evidence, helpers.success_archive(module, omit=name), 0, 0)
    expect_failure(
        module.validate_evidence,
        helpers.success_archive(module, campaign_mutator=lambda campaign: campaign.__setitem__("result.json", b"changed\n")), 0, 0,
    )
    expect_failure(
        module.validate_evidence,
        helpers.success_archive(module, campaign_mutator=lambda campaign: campaign.__setitem__("ARTIFACTS.sha256", b"0" * 64 + b"  ./result.json\n")), 0, 0,
    )
    expect_failure(
        module.validate_evidence,
        helpers.success_archive(module, member_mutator=helpers.set_member("transport/wrapper-combined.log", b"bad anchor\n")), 0, 0,
    )

    expect_failure(
        module.validate_evidence,
        helpers.failure_archive(module, manifest_mutator=lambda manifest: manifest["members"].reverse()), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        helpers.failure_archive(module, manifest_mutator=lambda manifest: manifest["members"].append(dict(manifest["members"][0]))), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        helpers.failure_archive(module, manifest_mutator=lambda manifest: manifest.__setitem__("unexpected", True)), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        helpers.failure_archive(module, manifest_mutator=lambda manifest: manifest["members"][0].__setitem__("sha256", "0" * 64)), 2, 0,
    )
    target = sorted(helpers.transport_members(module, helpers.status_record(module, 2, 0), 2))[0]
    expect_failure(module.validate_evidence, helpers.failure_archive(module, modes={target: 0o600}), 2, 0)
    expect_failure(
        module.validate_evidence,
        helpers.failure_archive(module, archive_mutator=lambda members: members.__setitem__(target, members[target] + b"x")), 2, 0,
    )
    expect_failure(module.validate_evidence, b"not-gzip", 2, 0)
    expect_failure(module.validate_evidence, helpers.tar_gz([("../escape", b"unsafe")]), 2, 0)
    expect_failure(module.validate_evidence, helpers.tar_gz([("duplicate", b"one"), ("duplicate", b"two")]), 2, 0)
    expect_failure(module.validate_evidence, helpers.tar_gz([], directory_member="transport"), 2, 0)

    complete = helpers.frame(failed, 2, 0, module.TERMINAL_MARKER)
    extracted, wrapper_status, transport_status = module.extract_evidence(complete)
    if extracted != failed or (wrapper_status, transport_status) != (2, 0) or not module.transport_completed(complete):
        fail("complete terminal evidence frame did not round-trip")
    for length in range(len(module.TERMINAL_MARKER)):
        partial = helpers.frame(failed, 2, 0, module.TERMINAL_MARKER[:length])
        extracted, wrapper_status, transport_status = module.extract_evidence(partial)
        if extracted != failed or (wrapper_status, transport_status) != (2, 0):
            fail(f"partial terminal trailer lost valid evidence: {length}")
        if module.transport_completed(partial):
            fail(f"partial terminal trailer falsely proved completion: {length}")
    corrupt_frames = (
        complete.replace(b"RUN002_EVIDENCE_BEGIN\n", b"", 1),
        complete.replace(b"RUN002_EVIDENCE_END\n", b"", 1),
        complete.replace(b"RUN002_EVIDENCE_BEGIN\n", b"RUN002_EVIDENCE_BEGIN\nRUN002_EVIDENCE_BEGIN\n", 1),
        complete.replace(b"RUN002_WRAPPER_EXIT_STATUS=2\n", b"RUN002_WRAPPER_EXIT_STATUS=256\n", 1),
        complete.replace(b"RUN002_TRANSPORT_POSTVALIDATION_STATUS=0\n", b"RUN002_TRANSPORT_POSTVALIDATION_STATUS=256\n", 1),
        complete.replace(f"EVIDENCE_BYTES={len(failed)}\n".encode(), f"EVIDENCE_BYTES={len(failed) + 1}\n".encode(), 1),
        complete.replace(digest(failed).encode(), b"0" * 64, 1),
        complete.replace(b"EVIDENCE_BASE64=", b"EVIDENCE_BASE64=!", 1),
        complete + b"trailing", complete + module.TERMINAL_MARKER,
    )
    for corrupt in corrupt_frames:
        expect_failure(module.extract_evidence, corrupt)
    nonadjacent = complete.replace(
        b"RUN002_TRANSPORT_POSTVALIDATION_STATUS=0\nRUN002_EVIDENCE_BEGIN\n",
        b"RUN002_TRANSPORT_POSTVALIDATION_STATUS=0\nunexpected\nRUN002_EVIDENCE_BEGIN\n", 1,
    )
    expect_failure(module.extract_evidence, nonadjacent)

    capture = json.loads(module.capture_payload(
        argv=argv, identities={}, driver=b"driver", stdout=complete, stderr=b"", exit_code=2,
        started_utc="2026-09-03T00:00:00Z", ended_utc="2026-09-03T00:00:01Z",
        elapsed_seconds=1.0, connection_processes_started=1, communicate_called=True,
    ))
    prior = capture.get("prior_attempt", {})
    chain = capture.get("authorization_chain", {})
    if (
        capture.get("transport_attempt") != 4
        or capture.get("automatic_retry_performed") is not False
        or capture.get("retry_performed_within_attempt") is not False
        or capture.get("retry_performed") is not False
        or capture.get("connection_processes_started") != 1
        or capture.get("attempt004_transport_authority_consumed") is not True
        or prior.get("number") != 3 or prior.get("driver_exit_status") != 1
        or prior.get("wrapper_invocations") != 0 or prior.get("wrapper_exit_status") is not None
        or prior.get("preclaim") is not True
        or chain.get("attempt004_superseded_authorization_sha256") != builder.FLAWED_AUTHORIZATION_ID[1]
        or chain.get("attempt004_authorization_builder_sha256") != builder.AUTHORIZATION_BUILDER_ID[1]
        or chain.get("attempt004_authorization_sha256") != builder.AUTHORIZATION_ID[1]
        or capture.get("stdin", {}).get("submitted_via_communicate") is not True
        or capture.get("stdin", {}).get("remote_full_consumption_proven") is not True
    ):
        fail("capture authority/prior-attempt/one-process fields differ")
    unstarted = json.loads(module.capture_payload(
        argv=argv, identities={}, driver=b"driver", stdout=b"", stderr=b"", exit_code=None,
        started_utc="2026-09-03T00:00:00Z", ended_utc="2026-09-03T00:00:01Z",
        elapsed_seconds=1.0, connection_processes_started=0, communicate_called=False,
        launcher_exception="synthetic pre-Popen failure",
    ))
    if unstarted.get("attempt004_transport_authority_consumed") is not False:
        fail("pre-Popen capture incorrectly consumes authority")

    helpers.dynamic_audit_mode(module)
    print(
        "RUN002_SCIENCE_ATTEMPT004_LAUNCHER_V2_HARNESS_PASS "
        f"builder={len(builder_payload)}:{digest(builder_payload)} "
        f"launcher={len(candidate)}:{digest(candidate)} "
        f"transport_template={len(template)}:{digest(template)} "
        f"transport_driver={len(driver)}:{digest(driver)} "
        "corrected_receipt=true superseded_receipt_local_only=true exact_owner_quote=true "
        "popen=1 communicate=1 shell_false=true ssh_processes=1 connection_attempts=1 "
        "prior_wrapper_invocations=0 prior_wrapper_exit=null authority_members=6 "
        "primary_status_keys=33 fallback_status_keys=34 success_failure_fallback=true "
        "partial_terminal_evidence_preserved=true all_mutations_rejected=true "
        "audit_network=false audit_process=false audit_outputs=false"
    )


if __name__ == "__main__":
    main()
