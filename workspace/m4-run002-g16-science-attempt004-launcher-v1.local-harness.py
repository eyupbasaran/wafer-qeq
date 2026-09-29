#!/usr/bin/env python3
"""OBSOLETE DRAFT: pinned to the superseded attempt-004 v1 authorization receipt."""

from __future__ import annotations

import ast
import base64
import contextlib
import gzip
import hashlib
import io
import json
import stat
import sys
import tarfile
import types
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parent
BUILDER = ROOT / "build-m4-run002-g16-science-attempt004-launcher-local-v1.py"
LAUNCHER = ROOT / "m4-run002-g16-science-attempt004-launch-once-v1.py"
EXPECTED_BUILDER = (56_389, "dd2c742170409bdebc5500cc0c423e3fbc58e2d24917c5d11bb8ac3c5a1ed82f")
EXPECTED_LAUNCHER = (50_561, "f732157bcd9ca34be8b7d4fe6ae8c3229f76389736fdb8acd21778787248549e")
OBSOLETE_REASON = "superseded A4 v1 receipt inserted a word absent from the owner's exact authorization"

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
EXPECTED_FALLBACK_STATUS_KEYS = EXPECTED_PRIMARY_STATUS_KEYS | {"primary_archive_builder_exit_status"}


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_SCIENCE_ATTEMPT004_LAUNCHER_HARNESS_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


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


def load_module(name: str, filename: Path, payload: bytes):
    compile(payload, str(filename), "exec")
    module = types.ModuleType(name)
    module.__file__ = str(filename)
    module.__package__ = None
    exec(compile(payload, str(filename), "exec"), module.__dict__)
    return module


def expect_failure(function, *args) -> None:
    try:
        function(*args)
    except SystemExit:
        return
    fail("adversarial mutation was accepted")


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def tar_gz(
    member_items: list[tuple[str, bytes]],
    *,
    modes: dict[str, int] | None = None,
    directory_member: str | None = None,
) -> bytes:
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w") as archive:
            for name, data in member_items:
                info = tarfile.TarInfo(name)
                info.size = len(data)
                info.mode = (modes or {}).get(name, 0o400)
                info.mtime = 0
                archive.addfile(info, io.BytesIO(data))
            if directory_member is not None:
                info = tarfile.TarInfo(directory_member)
                info.type = tarfile.DIRTYPE
                info.mode = 0o500
                info.mtime = 0
                archive.addfile(info)
    return raw.getvalue()


def finalize_archive(
    members: dict[str, bytes],
    *,
    manifest_mutator=None,
    archive_mutator=None,
    modes: dict[str, int] | None = None,
) -> bytes:
    manifest = {
        "schema": "waferqeq.m4-run002-curated-evidence-members.v1",
        "members": [
            {"path": name, "bytes": len(data), "sha256": digest(data), "mode": "0o400"}
            for name, data in sorted(members.items())
        ],
    }
    if manifest_mutator is not None:
        manifest_mutator(manifest)
    archived = dict(members)
    archived["transport/evidence-members.json"] = json_bytes(manifest)
    if archive_mutator is not None:
        archive_mutator(archived)
    return tar_gz(sorted(archived.items()), modes=modes)


def status_record(module, wrapper_status: int, transport_status: int) -> dict[str, object]:
    success = wrapper_status == 0 and transport_status == 0
    fallback = transport_status == 99
    record: dict[str, object] = {
        "schema": "waferqeq.m4-run002-g16-terminal-evidence.v1",
        "version": 1,
        "wrapper_exit_status": wrapper_status,
        "transport_postvalidation_status": transport_status,
        "preflight_utc": "2026-09-03T00:00:00Z",
        "wrapper_started_utc": "2026-09-03T00:00:01Z",
        "wrapper_ended_utc": "2026-09-03T00:00:02Z",
        "endpoint": module.EXPECTED_ENDPOINT,
        "repository": module.EXPECTED_REPOSITORY,
        "bundle": module.EXPECTED_BUNDLE,
        "preserved_qualification_state": {
            "before_sha256": "a" * 64, "after_sha256": "a" * 64, "unchanged": True,
        },
        "one_connection": True,
        "connections_this_attempt": 1,
        "transport_attempt": 4,
        "manual_retry_performed": True,
        "attempt004_transport_authority_consumed": True,
        "prior_attempt_number": 3,
        "prior_attempt_driver_exit_status": 1,
        "prior_attempt_wrapper_invocations": 0,
        "prior_attempt_wrapper_exit_status": None,
        "prior_attempt_preclaim": True,
        "attempt001_preclaim": True,
        "attempt002_preclaim": True,
        "attempt003_preclaim_preparation_failure": True,
        "attempt003_transport_authority_consumed": True,
        "unused_attempt003_wrapper_allowance_reusable": False,
        "automatic_retry_performed": False,
        "retry_performed_within_attempt": False,
        "retry_performed": False,
        "campaign_namespace_preserved_remote": success,
        "full_campaign_preserved_remote": success,
        "campaign_path": module.EXPECTED_CAMPAIGN,
        "selection_policy": (
            "minimal fallback after primary archive builder failure"
            if fallback else
            "curated observations and ledgers; full tree represented by inventory and preserved remotely"
        ),
    }
    if fallback:
        record["primary_archive_builder_exit_status"] = 17
    return record


def authority_members(module) -> dict[str, bytes]:
    return {
        "transport/attempt001-failure-closure.json": module.ATTEMPT001_CLOSURE.read_bytes(),
        "transport/attempt002-manual-retry-authorization.json": module.ATTEMPT002_AUTHORIZATION.read_bytes(),
        "transport/attempt002-failure-closure.json": module.ATTEMPT002_CLOSURE.read_bytes(),
        "transport/attempt003-manual-retry-authorization.json": module.ATTEMPT003_AUTHORIZATION.read_bytes(),
        "transport/attempt003-failure-closure.json": module.ATTEMPT003_CLOSURE.read_bytes(),
        "transport/manual-retry-authorization.json": module.ATTEMPT004_AUTHORIZATION.read_bytes(),
    }


def preflight_bytes(module) -> bytes:
    fields = {
        "old_state_before": "a" * 64,
        "attempt002_failure_closure_sha256": module.A2_CLOSURE_ID[1],
        "attempt003_authorization_sha256": module.A3_AUTHORIZATION_ID[1],
        "attempt003_failure_closure_sha256": module.A3_CLOSURE_ID[1],
        "attempt004_authorization_sha256": module.A4_AUTHORIZATION_ID[1],
        "gate_e_bytes": str(module.INPUTS[module.GATE_E][0]),
        "gate_e_sha256": module.INPUTS[module.GATE_E][1],
        "bundle_bytes": str(module.INPUTS[module.BUNDLE][0]),
        "bundle_sha256": module.INPUTS[module.BUNDLE][1],
    }
    return "".join(f"{key}={value}\n" for key, value in fields.items()).encode()


def transport_members(module, status: dict[str, object], wrapper_status: int) -> dict[str, bytes]:
    return {
        "transport/status.json": json_bytes(status),
        "transport/campaign-inventory.jsonl": b"",
        "transport/wrapper-combined.log": b"synthetic wrapper observation\n",
        "transport/wrapper-status.txt": (
            b"wrapper_started_utc=2026-09-03T00:00:01Z\n"
            b"wrapper_ended_utc=2026-09-03T00:00:02Z\n" +
            f"wrapper_exit_status={wrapper_status}\n".encode() +
            b"tee_exit_status=0\nwrapper_invocations=1\n"
        ),
        "transport/gate-e-tar-audit.txt": b"gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365\n",
        "transport/transport-preflight.txt": preflight_bytes(module),
        "transport/prelaunch-process-census.txt": b"synthetic prelaunch census: no conflicting process\n",
        "transport/bundle-verify.log": b"synthetic bundle verification passed\n",
        **authority_members(module),
    }


def failure_archive(
    module,
    *,
    status_mutator=None,
    member_mutator=None,
    manifest_mutator=None,
    archive_mutator=None,
    modes: dict[str, int] | None = None,
) -> bytes:
    status = status_record(module, 2, 0)
    if status_mutator is not None:
        status_mutator(status)
    members = transport_members(module, status, 2)
    if member_mutator is not None:
        member_mutator(members)
    return finalize_archive(
        members, manifest_mutator=manifest_mutator, archive_mutator=archive_mutator, modes=modes,
    )


def fallback_archive(module, *, status_mutator=None, member_mutator=None) -> bytes:
    status = status_record(module, 0, 99)
    if status_mutator is not None:
        status_mutator(status)
    members = transport_members(module, status, 0)
    if member_mutator is not None:
        member_mutator(members)
    return finalize_archive(members)


def success_archive(
    module,
    *,
    omit: str | None = None,
    campaign_mutator=None,
    member_mutator=None,
) -> bytes:
    status = status_record(module, 0, 0)
    arm_roots = (
        "qualification/packed-exact", "qualification/packed-sparse",
        "retained/pair-a-packed-exact", "retained/pair-a-packed-sparse",
        "retained/pair-b-packed-sparse", "retained/pair-b-packed-exact",
    )
    campaign: dict[str, bytes] = {
        "result.json": b'{"result":"synthetic"}\n',
        "verification.json": b'{"verification":"synthetic"}\n',
        "qualification/result.json": b'{"qualification":"synthetic"}\n',
        "qualification/verification.json": b'{"verification":"synthetic"}\n',
        "records/m4-compiled-v2-audit.json": b'{"compile":"synthetic"}\n',
        "records/host-record.json": b'{"host":"synthetic"}\n',
    }
    for arm in arm_roots:
        campaign[f"{arm}/capture.npz"] = (arm + ":capture").encode()
        campaign[f"{arm}/child.json"] = json_bytes({"arm": arm})
    if omit is not None:
        campaign.pop(omit)
    artifacts = b"".join(
        f"{digest(data)}  ./{name}\n".encode() for name, data in sorted(campaign.items())
    )
    campaign["ARTIFACTS.sha256"] = artifacts
    if campaign_mutator is not None:
        campaign_mutator(campaign)
    inventory = b"".join(
        json_bytes({
            "path": name, "type": "file", "mode": "0o400", "nlink": 1,
            "size_bytes": len(data), "sha256": digest(data),
        })
        for name, data in sorted(campaign.items())
    )
    members = transport_members(module, status, 0)
    members.update({
        "transport/campaign-inventory.jsonl": inventory,
        "transport/wrapper-combined.log": (
            b"synthetic success\n" +
            f"{digest(artifacts)}  {module.EXPECTED_CAMPAIGN}/ARTIFACTS.sha256\n".encode()
        ),
        "claim/activation-gate-initial.json": b"{}\n",
        "claim/claim.txt": b"synthetic claim\n",
        "claim/live-process-census.txt": b"synthetic census\n",
    })
    members.update({f"campaign/{name}": data for name, data in campaign.items()})
    if member_mutator is not None:
        member_mutator(members)
    return finalize_archive(members)


def frame(payload: bytes, wrapper_status: int, transport_status: int, trailer: bytes) -> bytes:
    return (
        b"synthetic prefix\n" +
        f"RUN002_WRAPPER_EXIT_STATUS={wrapper_status}\n".encode() +
        f"RUN002_TRANSPORT_POSTVALIDATION_STATUS={transport_status}\n".encode() +
        b"RUN002_EVIDENCE_BEGIN\n" +
        f"EVIDENCE_BYTES={len(payload)}\n".encode() +
        f"EVIDENCE_SHA256={digest(payload)}\n".encode() +
        b"EVIDENCE_BASE64=" + base64.b64encode(payload) +
        b"\nRUN002_EVIDENCE_END\n" + trailer
    )


def set_member(name: str, value: bytes):
    def mutate(members: dict[str, bytes]) -> None:
        members[name] = value
    return mutate


def mutate_status_key(key: str, value: object):
    def mutate(status: dict[str, object]) -> None:
        status[key] = value
    return mutate


def static_launcher_audit(payload: bytes) -> tuple[ast.Module, str]:
    tree = ast.parse(payload, filename=str(LAUNCHER))
    text = payload.decode("utf-8")
    popen_calls: list[ast.Call] = []
    communicate_calls: list[ast.Call] = []
    other_process_calls: list[ast.Call] = []
    forbidden_calls: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "subprocess":
            if fn.attr == "Popen":
                popen_calls.append(node)
            elif fn.attr in {"run", "call", "check_call", "check_output", "getoutput", "getstatusoutput"}:
                other_process_calls.append(node)
        if isinstance(fn, ast.Attribute) and fn.attr == "communicate":
            communicate_calls.append(node)
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "os" and fn.attr in {"system", "popen", "spawnl", "spawnv", "execv", "execve"}:
            forbidden_calls.append(fn.attr)
    if len(popen_calls) != 1 or len(communicate_calls) != 1 or other_process_calls or forbidden_calls:
        fail("launcher process cardinality differs")
    popen = popen_calls[0]
    shell_values = [item.value for item in popen.keywords if item.arg == "shell"]
    if len(shell_values) != 1 or not isinstance(shell_values[0], ast.Constant) or shell_values[0].value is not False:
        fail("launcher Popen shell=False contract differs")
    communicate = communicate_calls[0]
    if not isinstance(communicate.func, ast.Attribute) or not isinstance(communicate.func.value, ast.Name) or communicate.func.value.id != "process":
        fail("launcher communicate receiver differs")
    if len(communicate.keywords) != 1 or communicate.keywords[0].arg != "input" or not isinstance(communicate.keywords[0].value, ast.Name) or communicate.keywords[0].value.id != "driver":
        fail("launcher communicate(input=driver) contract differs")
    required_order = (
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
        positions = [text.index(token) for token in required_order]
    except ValueError as exc:
        fail(f"launcher chronology token absent: {exc}")
    if positions != sorted(positions):
        fail("launcher raw/capture/parse/publish/decision chronology differs")
    if text.count("subprocess.Popen(") != 1 or text.count("process.communicate(input=driver)") != 1:
        fail("launcher textual one-process contract differs")
    if "timeout=" in text or "for attempt in" in text.lower() or "while True" in text:
        fail("launcher contains timeout/retry behavior")
    for name in ("socket", "requests", "urllib", "paramiko", "fabric", "scp", "rsync"):
        for node in tree.body:
            if isinstance(node, ast.Import) and any(alias.name.split(".")[0] == name for alias in node.names):
                fail(f"launcher imports alternate transport module: {name}")
            if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == name:
                fail(f"launcher imports alternate transport module: {name}")
    return tree, text


def dynamic_audit_mode(module) -> None:
    outputs = (module.RAW_STDOUT, module.RAW_STDERR, module.CAPTURE, module.EVIDENCE)
    before = [(path.exists(), path.is_symlink()) for path in outputs]
    if any(exists or symlink for exists, symlink in before):
        fail("attempt-004 output exists before offline Audit test")
    original_popen = module.subprocess.Popen
    original_argv = sys.argv
    invoked = False

    def forbidden_popen(*_args, **_kwargs):
        nonlocal invoked
        invoked = True
        fail("Audit mode attempted to start a process")

    buffer = io.StringIO()
    module.subprocess.Popen = forbidden_popen
    sys.argv = [str(LAUNCHER), "--mode", "Audit"]
    try:
        with contextlib.redirect_stdout(buffer):
            module.main()
    finally:
        module.subprocess.Popen = original_popen
        sys.argv = original_argv
    after = [(path.exists(), path.is_symlink()) for path in outputs]
    if invoked or before != after or any(exists or symlink for exists, symlink in after):
        fail("Audit mode process/output contract differs")
    line = buffer.getvalue().encode()
    if not line.startswith(b"RUN002_SCIENCE_ATTEMPT004_LAUNCH_AUDIT_PASS "):
        fail("Audit mode declaration differs")
    if b"network_used=false process_started=false outputs_created=false" not in line:
        fail("Audit mode action declaration differs")


def main() -> None:
    fail(f"obsolete draft; do not validate or publish: {OBSOLETE_REASON}")
    builder_payload = stable_read(BUILDER, EXPECTED_BUILDER)
    builder = load_module("_attempt004_launcher_builder", BUILDER, builder_payload)
    source = builder.stable_read(builder.SOURCE_LAUNCHER, builder.SOURCE_LAUNCHER_ID)
    transport_builder = builder.stable_read(builder.TRANSPORT_BUILDER, builder.TRANSPORT_BUILDER_ID)
    builder.stable_read(builder.TRANSPORT_HARNESS, builder.TRANSPORT_HARNESS_ID)
    template, driver = builder.derive_transport(transport_builder)
    candidate = builder.build_launcher(source)
    builder.audit_candidate(candidate)
    if (len(candidate), digest(candidate)) != EXPECTED_LAUNCHER:
        fail("in-memory launcher candidate identity differs")
    if (len(template), digest(template)) != builder.TRANSPORT_TEMPLATE_ID:
        fail("in-memory transport template identity differs")
    if (len(driver), digest(driver)) != builder.TRANSPORT_DRIVER_ID:
        fail("in-memory transport driver identity differs")
    if LAUNCHER.exists() or LAUNCHER.is_symlink():
        stable_read(LAUNCHER, EXPECTED_LAUNCHER)

    _tree, text = static_launcher_audit(candidate)
    module = load_module("_run002_attempt004_launcher", LAUNCHER, candidate)
    if module.PRIMARY_STATUS_KEYS != EXPECTED_PRIMARY_STATUS_KEYS or len(module.PRIMARY_STATUS_KEYS) != 33:
        fail("primary status key set is not exactly 33 keys")
    if module.FALLBACK_STATUS_KEYS != EXPECTED_FALLBACK_STATUS_KEYS or len(module.FALLBACK_STATUS_KEYS) != 34:
        fail("fallback status key set is not exactly primary plus one key")
    if module.EXPECTED_CAMPAIGN != "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v4/results/m4-v2-run-002":
        fail("fresh attempt-004 campaign namespace differs")
    if driver.count(b"readonly TAG='run002-a2-0cd4f62da6f2-science-v4'") != 1:
        fail("transport driver fresh namespace differs")
    if driver.count(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null') != 1:
        fail("transport driver wrapper invocation boundary differs")

    argv = module.ssh_argv()
    if argv[0] != r"C:\Windows\System32\OpenSSH\ssh.exe" or argv.count("ubuntu@13.60.31.131") != 1 or argv[-1] != module.REMOTE_COMMAND:
        fail("launcher SSH executable/endpoint/remote command differs")
    required_ssh = (
        "ConnectionAttempts=1", "ConnectTimeout=15", "ServerAliveInterval=30", "ServerAliveCountMax=6",
        "StrictHostKeyChecking=yes", "HostKeyAlgorithms=ssh-ed25519", "HostKeyAlias=13.60.31.131",
        "CheckHostIP=yes", "BatchMode=yes", "IdentityAgent=none", "PasswordAuthentication=no",
        "ProxyCommand=none", "ProxyJump=none", "ControlMaster=no", "ControlPath=none",
        "ControlPersist=no", "ClearAllForwardings=yes", "ForwardAgent=no", "ForwardX11=no",
        "Tunnel=no", "PermitLocalCommand=no", "RequestTTY=no", "EscapeChar=none",
    )
    for token in required_ssh:
        if argv.count(token) != 1:
            fail(f"required unique SSH argument absent: {token}")

    auth = module.ATTEMPT004_AUTHORIZATION.read_bytes()
    module.validate_authorization(auth)
    auth_record = json.loads(auth)
    for key, bad in (
        ("version", True), ("attempt", 3), ("status", "owner-manual-retry-denied"),
        ("connection_attempts_exactly", 2), ("wrapper_invocations_maximum", 2),
        ("attempt003_transport_authority_consumed_before_attempt", False),
        ("unused_attempt003_wrapper_allowance_reusable", True),
        ("attempt004_transport_authority_newly_authorized", False),
        ("automatic_retry_authorized", True), ("retry_within_attempt_authorized", True),
        ("physical_wse3_execution_authorized", True),
    ):
        mutated = dict(auth_record)
        mutated[key] = bad
        expect_failure(module.validate_authorization, json_bytes(mutated))
    duplicated = auth.replace(b'{', b'{"schema":"duplicate",', 1)
    expect_failure(module.validate_authorization, duplicated)

    failed = failure_archive(module)
    failure_report = module.validate_evidence(failed, 2, 0)
    if failure_report.get("members", 0) < 15 or failure_report.get("inventory_entries") != 0:
        fail("primary failure evidence report differs")
    succeeded = success_archive(module)
    success_report = module.validate_evidence(succeeded, 0, 0)
    if success_report.get("inventory_entries", 0) != 19:
        fail("success evidence inventory report differs")
    fallback = fallback_archive(module)
    fallback_report = module.validate_evidence(fallback, 0, 99)
    if len(fallback_report.get("status", {})) != 34 or fallback_report.get("inventory_entries") != 0:
        fail("fallback evidence report differs")

    status_bad_values: dict[str, object] = {
        "schema": "wrong", "version": True, "wrapper_exit_status": 0,
        "transport_postvalidation_status": 1, "preflight_utc": "2026-09-05T00:00:00Z",
        "wrapper_started_utc": 1, "wrapper_ended_utc": "not-a-time",
        "endpoint": {}, "repository": {}, "bundle": {},
        "preserved_qualification_state": {"before_sha256": "a" * 64, "after_sha256": "b" * 64, "unchanged": True},
        "one_connection": False, "connections_this_attempt": 2, "transport_attempt": 3,
        "manual_retry_performed": False, "attempt004_transport_authority_consumed": False,
        "prior_attempt_number": 2, "prior_attempt_driver_exit_status": 0,
        "prior_attempt_wrapper_invocations": 1, "prior_attempt_wrapper_exit_status": 0,
        "prior_attempt_preclaim": False, "attempt001_preclaim": False, "attempt002_preclaim": False,
        "attempt003_preclaim_preparation_failure": False,
        "attempt003_transport_authority_consumed": False,
        "unused_attempt003_wrapper_allowance_reusable": True,
        "automatic_retry_performed": True, "retry_performed_within_attempt": True,
        "retry_performed": True, "campaign_namespace_preserved_remote": 1,
        "full_campaign_preserved_remote": 1,
        "campaign_path": module.EXPECTED_CAMPAIGN + "-wrong", "selection_policy": "wrong",
    }
    if set(status_bad_values) != EXPECTED_PRIMARY_STATUS_KEYS:
        fail("status mutation coverage differs")
    for key in sorted(EXPECTED_PRIMARY_STATUS_KEYS):
        expect_failure(
            module.validate_evidence,
            failure_archive(module, status_mutator=lambda value, key=key: value.pop(key)),
            2, 0,
        )
        expect_failure(
            module.validate_evidence,
            failure_archive(module, status_mutator=mutate_status_key(key, status_bad_values[key])),
            2, 0,
        )
    expect_failure(
        module.validate_evidence,
        failure_archive(module, status_mutator=mutate_status_key("unexpected", True)), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        fallback_archive(module, status_mutator=lambda value: value.pop("primary_archive_builder_exit_status")), 0, 99,
    )
    expect_failure(
        module.validate_evidence,
        fallback_archive(module, status_mutator=mutate_status_key("primary_archive_builder_exit_status", 0)), 0, 99,
    )
    expect_failure(module.validate_evidence, failed, True, 0)
    expect_failure(module.validate_evidence, failed, 2, False)

    authorities = authority_members(module)
    if len(authorities) != 6:
        fail("authority fixture count differs")
    for name in sorted(authorities):
        expect_failure(
            module.validate_evidence,
            failure_archive(module, member_mutator=lambda members, name=name: members.__setitem__(name, members[name] + b" ")),
            2, 0,
        )
    expect_failure(
        module.validate_evidence,
        failure_archive(module, member_mutator=set_member("transport/attempt005-manual-retry-authorization.json", auth)),
        2, 0,
    )
    expect_failure(
        module.validate_evidence,
        failure_archive(module, member_mutator=lambda members: members.pop("transport/attempt003-failure-closure.json")),
        2, 0,
    )

    expect_failure(
        module.validate_evidence,
        failure_archive(module, member_mutator=set_member("transport/gate-e-tar-audit.txt", b"gate_e_tar_audit=fail\n")), 2, 0,
    )
    preflight_mutations = {
        "old_state_before": "b" * 64,
        "attempt002_failure_closure_sha256": "0" * 64,
        "attempt003_authorization_sha256": "0" * 64,
        "attempt003_failure_closure_sha256": "0" * 64,
        "attempt004_authorization_sha256": "0" * 64,
        "gate_e_bytes": "1", "gate_e_sha256": "0" * 64,
        "bundle_bytes": "1", "bundle_sha256": "0" * 64,
    }
    for key, bad in preflight_mutations.items():
        fields = preflight_bytes(module).decode().splitlines()
        altered = "\n".join((f"{key}={bad}" if line.startswith(key + "=") else line) for line in fields) + "\n"
        expect_failure(
            module.validate_evidence,
            failure_archive(module, member_mutator=set_member("transport/transport-preflight.txt", altered.encode())),
            2, 0,
        )
    for bad_wrapper in (
        b"wrapper_exit_status=2\nwrapper_invocations=0\n",
        b"wrapper_exit_status=0\nwrapper_invocations=1\n",
        b"wrapper_exit_status=2\nwrapper_exit_status=2\nwrapper_invocations=1\n",
        b"wrapper_exit_status=two\nwrapper_invocations=1\n",
    ):
        expect_failure(
            module.validate_evidence,
            failure_archive(module, member_mutator=set_member("transport/wrapper-status.txt", bad_wrapper)),
            2, 0,
        )

    required_success = {
        "result.json", "verification.json", "qualification/result.json",
        "qualification/verification.json", "records/m4-compiled-v2-audit.json",
        "records/host-record.json",
    }
    for arm in (
        "qualification/packed-exact", "qualification/packed-sparse",
        "retained/pair-a-packed-exact", "retained/pair-a-packed-sparse",
        "retained/pair-b-packed-sparse", "retained/pair-b-packed-exact",
    ):
        required_success.add(f"{arm}/capture.npz")
        required_success.add(f"{arm}/child.json")
    for name in sorted(required_success):
        expect_failure(module.validate_evidence, success_archive(module, omit=name), 0, 0)
    expect_failure(
        module.validate_evidence,
        success_archive(module, campaign_mutator=lambda campaign: campaign.__setitem__("result.json", b"changed\n")),
        0, 0,
    )
    expect_failure(
        module.validate_evidence,
        success_archive(module, campaign_mutator=lambda campaign: campaign.__setitem__("ARTIFACTS.sha256", b"0" * 64 + b"  ./result.json\n")),
        0, 0,
    )
    expect_failure(
        module.validate_evidence,
        success_archive(module, member_mutator=set_member("transport/wrapper-combined.log", b"wrong terminal anchor\n")),
        0, 0,
    )

    expect_failure(
        module.validate_evidence,
        failure_archive(module, manifest_mutator=lambda manifest: manifest["members"].reverse()), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        failure_archive(module, manifest_mutator=lambda manifest: manifest["members"].append(dict(manifest["members"][0]))), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        failure_archive(module, manifest_mutator=lambda manifest: manifest.__setitem__("unexpected", True)), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        failure_archive(module, manifest_mutator=lambda manifest: manifest["members"][0].__setitem__("sha256", "0" * 64)), 2, 0,
    )
    manifest_target = sorted(transport_members(module, status_record(module, 2, 0), 2))[0]
    expect_failure(
        module.validate_evidence,
        failure_archive(module, modes={manifest_target: 0o600}), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        failure_archive(module, archive_mutator=lambda members: members.__setitem__(manifest_target, members[manifest_target] + b"x")), 2, 0,
    )
    expect_failure(module.validate_evidence, b"not-gzip", 2, 0)
    expect_failure(module.validate_evidence, tar_gz([("../escape", b"unsafe")]), 2, 0)
    expect_failure(module.validate_evidence, tar_gz([("duplicate", b"one"), ("duplicate", b"two")]), 2, 0)
    expect_failure(module.validate_evidence, tar_gz([], directory_member="transport"), 2, 0)

    complete_frame = frame(failed, 2, 0, module.TERMINAL_MARKER)
    extracted, wrapper_status, transport_status = module.extract_evidence(complete_frame)
    if extracted != failed or (wrapper_status, transport_status) != (2, 0) or not module.transport_completed(complete_frame):
        fail("complete evidence frame did not round-trip")
    for length in range(len(module.TERMINAL_MARKER)):
        partial = frame(failed, 2, 0, module.TERMINAL_MARKER[:length])
        extracted, wrapper_status, transport_status = module.extract_evidence(partial)
        if extracted != failed or (wrapper_status, transport_status) != (2, 0):
            fail(f"partial terminal trailer did not preserve evidence: {length}")
        if module.transport_completed(partial):
            fail(f"partial terminal trailer falsely proved completion: {length}")
    frame_mutations = (
        complete_frame.replace(b"RUN002_EVIDENCE_BEGIN\n", b"", 1),
        complete_frame.replace(b"RUN002_EVIDENCE_END\n", b"", 1),
        complete_frame.replace(b"RUN002_EVIDENCE_BEGIN\n", b"RUN002_EVIDENCE_BEGIN\nRUN002_EVIDENCE_BEGIN\n", 1),
        complete_frame.replace(b"RUN002_WRAPPER_EXIT_STATUS=2\n", b"RUN002_WRAPPER_EXIT_STATUS=256\n", 1),
        complete_frame.replace(b"RUN002_TRANSPORT_POSTVALIDATION_STATUS=0\n", b"RUN002_TRANSPORT_POSTVALIDATION_STATUS=256\n", 1),
        complete_frame.replace(f"EVIDENCE_BYTES={len(failed)}\n".encode(), f"EVIDENCE_BYTES={len(failed) + 1}\n".encode(), 1),
        complete_frame.replace(digest(failed).encode(), b"0" * 64, 1),
        complete_frame.replace(b"EVIDENCE_BASE64=", b"EVIDENCE_BASE64=!", 1),
        complete_frame + b"trailing",
        complete_frame + module.TERMINAL_MARKER,
    )
    for mutated in frame_mutations:
        expect_failure(module.extract_evidence, mutated)
    nonadjacent = complete_frame.replace(
        b"RUN002_TRANSPORT_POSTVALIDATION_STATUS=0\nRUN002_EVIDENCE_BEGIN\n",
        b"RUN002_TRANSPORT_POSTVALIDATION_STATUS=0\nunexpected\nRUN002_EVIDENCE_BEGIN\n",
        1,
    )
    expect_failure(module.extract_evidence, nonadjacent)

    capture = json.loads(module.capture_payload(
        argv=argv, identities={}, driver=b"driver", stdout=complete_frame, stderr=b"",
        exit_code=2, started_utc="2026-09-03T00:00:00Z",
        ended_utc="2026-09-03T00:00:01Z", elapsed_seconds=1.0,
        connection_processes_started=1, communicate_called=True,
    ))
    prior = capture.get("prior_attempt", {})
    if (
        capture.get("transport_attempt") != 4
        or capture.get("manual_retry_performed") is not True
        or capture.get("automatic_retry_performed") is not False
        or capture.get("retry_performed_within_attempt") is not False
        or capture.get("retry_performed") is not False
        or capture.get("connection_processes_started") != 1
        or capture.get("attempt004_transport_authority_consumed") is not True
        or prior.get("number") != 3
        or prior.get("driver_exit_status") != 1
        or prior.get("wrapper_invocations") != 0
        or prior.get("wrapper_exit_status") is not None
        or prior.get("preclaim") is not True
        or capture.get("stdin", {}).get("submitted_via_communicate") is not True
        or capture.get("stdin", {}).get("remote_full_consumption_proven") is not True
    ):
        fail("capture authority/prior-attempt/one-process fields differ")
    unstarted = json.loads(module.capture_payload(
        argv=argv, identities={}, driver=b"driver", stdout=b"", stderr=b"",
        exit_code=None, started_utc="2026-09-03T00:00:00Z",
        ended_utc="2026-09-03T00:00:01Z", elapsed_seconds=1.0,
        connection_processes_started=0, communicate_called=False,
        launcher_exception="synthetic pre-Popen failure",
    ))
    if unstarted.get("attempt004_transport_authority_consumed") is not False or unstarted.get("connection_processes_started") != 0:
        fail("pre-Popen capture incorrectly consumes attempt-004 transport authority")

    dynamic_audit_mode(module)
    print(
        "RUN002_SCIENCE_ATTEMPT004_LAUNCHER_HARNESS_PASS "
        f"builder={len(builder_payload)}:{digest(builder_payload)} "
        f"launcher={len(candidate)}:{digest(candidate)} "
        f"transport_template={len(template)}:{digest(template)} "
        f"transport_driver={len(driver)}:{digest(driver)} "
        "popen=1 communicate=1 shell_false=true ssh_processes=1 connection_attempts=1 "
        "transport_attempt=4 prior_wrapper_invocations=0 prior_wrapper_exit=null "
        "authority_members=6 primary_status_keys=33 fallback_status_keys=34 "
        "success_failure_fallback_evidence=true partial_terminal_evidence_preserved=true "
        "all_mutations_rejected=true audit_network=false audit_process=false audit_outputs=false"
    )


if __name__ == "__main__":
    main()
