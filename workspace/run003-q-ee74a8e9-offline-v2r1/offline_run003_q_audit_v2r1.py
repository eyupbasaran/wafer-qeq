#!/usr/bin/env python3
"""Offline-only adversarial audit for the Run003 Q package and transport."""

from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from typing import Any


HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parent / "wafer-qeq-m4"
GOVERNANCE_COMMIT = "ee74a8e959ccf388c71ceaf0d1c0242b3cd40ef2"
GIT_BASH = Path(r"C:\Program Files\Git\usr\bin\bash.exe")
GIT_BASH_BYTES = 2_553_064
GIT_BASH_SHA256 = "fc362aae1f217d34d02237d99527839dd6cf85b37c7a0277109400bfa0faa594"
GIT_EXE = Path(r"C:\Program Files\Git\cmd\git.exe")
GIT_EXE_BYTES = 46_480
GIT_EXE_SHA256 = "da240fe9bc24895b3e04150a4990b8a6ff329ecabcd8f19684c2cc310da5ef3f"
BINDPATH_REGRESSION_BYTES = 15_182
BINDPATH_REGRESSION_SHA256 = "5fff9e43360656530b57a57862c001934bf9cf5a0d1640df50664389d066698e"
SHELL_LEDGER_REGRESSION_BYTES = 23_573
SHELL_LEDGER_REGRESSION_SHA256 = "41f2b2e036396afaf08e62bef996b64bcde4d8dadbd7ce31e6b2e410969f7cce"
FROZEN_V2 = HERE.parent / "run003-q-ee74a8e9-offline-v2"
FROZEN_V2_FILE_COUNT = 85
FROZEN_V2_MANIFEST_BYTES = 10_483
FROZEN_V2_MANIFEST_SHA256 = "9faa33ee1b4fc44d62868f431f6cb96d2577939460cec5ca03935c0b2d7287a7"
V2_NAMESPACE = "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2"
V2_CONTROL = "/home/ubuntu/waferqeq-run003-unbound-control-f388c71ceaf0.txt"


class AuditError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise AuditError(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        fail(f"cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def source(path: Path) -> bytes:
    before = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"source identity differs: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    if tuple(getattr(before, field) for field in fields) != tuple(
        getattr(after, field) for field in fields
    ) or len(payload) != before.st_size:
        fail(f"source changed while read: {path}")
    if b"\r" in payload or not payload.endswith(b"\n"):
        fail(f"source is not LF-terminated LF-only text: {path}")
    return payload


def stable_any(
    path: Path, *, label: str, expected_nlink: int | None = 1
) -> bytes:
    before = path.lstat()
    if (
        path.is_symlink()
        or not stat.S_ISREG(before.st_mode)
        or (expected_nlink is not None and before.st_nlink != expected_nlink)
    ):
        fail(f"{label} identity differs: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    if tuple(getattr(before, field) for field in fields) != tuple(
        getattr(after, field) for field in fields
    ) or len(payload) != before.st_size:
        fail(f"{label} changed while read: {path}")
    return payload


def frozen_v2_snapshot() -> dict[str, object]:
    metadata = FROZEN_V2.lstat()
    if FROZEN_V2.is_symlink() or not stat.S_ISDIR(metadata.st_mode):
        fail("frozen v2 root identity differs")
    entries = list(FROZEN_V2.rglob("*"))
    if any(entry.is_symlink() for entry in entries):
        fail("frozen v2 contains a symlink")
    rows: list[str] = []
    for path in sorted(
        (entry for entry in entries if entry.is_file()),
        key=lambda entry: entry.relative_to(FROZEN_V2).as_posix(),
    ):
        payload = stable_any(path, label="frozen v2 file", expected_nlink=None)
        rows.append(
            f"{path.relative_to(FROZEN_V2).as_posix()}|{len(payload)}|{sha256(payload)}"
        )
    manifest = ("\n".join(rows) + "\n").encode("utf-8")
    if (
        len(rows) != FROZEN_V2_FILE_COUNT
        or len(manifest) != FROZEN_V2_MANIFEST_BYTES
        or sha256(manifest) != FROZEN_V2_MANIFEST_SHA256
    ):
        fail("frozen v2 byte inventory differs")
    return {
        "file_count": len(rows),
        "manifest_bytes": len(manifest),
        "manifest_sha256": sha256(manifest),
    }


def exact_qualifier_delta() -> dict[str, object]:
    frozen = stable_any(
        FROZEN_V2 / "run003_q_qualify_v2.sh", label="frozen v2 qualifier"
    )
    candidate = source(HERE / "run003_q_qualify_v2.sh")
    replacements = (
        (
            b"  'commands_m4_sparse_multicast_run003[.]sh'\n",
            b"  'commands_m4_sparse_multicast_run003.sh'\n",
        ),
        (
            b"  'commands_m4_sparse_multicast_run002[.]sh'\n",
            b"  'commands_m4_sparse_multicast_run002.sh'\n",
        ),
        (
            b"  'commands_m4_sparse_multicast[.]sh'\n",
            b"  'commands_m4_sparse_multicast.sh'\n",
        ),
        (
            b"  'm4_run003_activation_gate[.]py'\n",
            b"  'm4_run003_activation_gate.py'\n",
        ),
        (
            b"  'm4_run002_activation_gate[.]py'\n",
            b"  'm4_run002_activation_gate.py'\n",
        ),
        (
            b"  'run_m4_sparse_multicast[.]py'\n",
            b"  'run_m4_sparse_multicast.py'\n",
        ),
    )
    expected = frozen
    for old, new in replacements:
        if frozen.count(old) != 1 or candidate.count(old) != 0 or candidate.count(new) != 1:
            fail("qualifier six-replacement cardinality differs")
        expected = expected.replace(old, new, 1)
    if candidate != expected:
        fail("v2r1 qualifier has a delta beyond the six specified pattern replacements")
    return {
        "candidate": {"bytes": len(candidate), "sha256": sha256(candidate)},
        "frozen_v2": {"bytes": len(frozen), "sha256": sha256(frozen)},
        "replacement_count": len(replacements),
        "status": "exact-six-process-pattern-replacements-only",
    }


def offline_environment() -> dict[str, str]:
    # A from-scratch environment prevents inherited Git/Bash/Python startup
    # hooks, proxy helpers, and user configuration from widening an offline
    # audit into an unreviewed action.
    return {
        "HOME": str(HERE / "nonexistent-home"),
        "PATH": (
            r"C:\Windows\System32;C:\Program Files\Git\cmd;"
            r"C:\Program Files\Git\mingw64\bin;C:\Program Files\Git\usr\bin"
        ),
        "LC_ALL": "C",
        "LANG": "C",
        "TZ": "UTC",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_PAGER": "cat",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
    }


def run_local(command: list[str], *, cwd: Path = HERE) -> subprocess.CompletedProcess[bytes]:
    result = subprocess.run(
        command,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=120,
        shell=False,
        env=offline_environment(),
    )
    if result.returncode != 0:
        fail(
            f"offline command failed ({result.returncode}): {command!r}; "
            f"stderr={result.stderr.decode('utf-8', errors='replace')[:1000]!r}"
        )
    return result


def verify_repository() -> str:
    bash_payload = stable_any(GIT_BASH, label="pinned direct Git Bash")
    if len(bash_payload) != GIT_BASH_BYTES or sha256(bash_payload) != GIT_BASH_SHA256:
        fail("fixed direct Git Bash identity differs")
    git_payload = GIT_EXE.read_bytes()
    git_metadata = GIT_EXE.lstat()
    if (
        GIT_EXE.is_symlink()
        or not stat.S_ISREG(git_metadata.st_mode)
        or git_metadata.st_nlink != 2
        or len(git_payload) != GIT_EXE_BYTES
        or sha256(git_payload) != GIT_EXE_SHA256
    ):
        fail("fixed Git executable identity differs")
    prefix = [
        str(GIT_EXE),
        "-c", "core.hooksPath=/dev/null",
        "-c", "core.fsmonitor=false",
        "-c", "core.untrackedCache=false",
        "-c", "pack.threads=1",
    ]
    before = run_local(
        [*prefix, "status", "--porcelain=v1", "--untracked-files=all"], cwd=REPOSITORY
    ).stdout
    if before:
        fail("tracked repository is not clean")
    head = run_local([*prefix, "rev-parse", "HEAD^{commit}"], cwd=REPOSITORY).stdout.decode("ascii").strip()
    if head != GOVERNANCE_COMMIT:
        fail("tracked repository HEAD differs")
    return sha256(before + head.encode("ascii"))


def compile_sources() -> dict[str, str]:
    identities: dict[str, str] = {}
    ordinary = [
        "build_run003_q_package_v2r1.py",
        "materialize_run003_q_driver_v2r1.py",
        "materialize_run003_q_launcher_v2r1.py",
        "offline_run003_q_bindpath_regression_v2r1.py",
        "offline_run003_q_shell_ledger_regression_v2r1.py",
        "offline_run003_q_audit_v2r1.py",
        "preserve_run003_q_attempt_v1_failure_v2r1.py",
        "run003_q_artifact_tools_v2.py",
        "run003_q_container_probe_v2.py",
        "run003_q_record_builder_v2.py",
    ]
    for name in ordinary:
        payload = source(HERE / name)
        compile(payload, str(HERE / name), "exec")
        identities[name] = sha256(payload)
        if name == "offline_run003_q_bindpath_regression_v2r1.py" and (
            len(payload) != BINDPATH_REGRESSION_BYTES
            or identities[name] != BINDPATH_REGRESSION_SHA256
        ):
            fail("frozen bind-path regression source identity differs")
        if name == "offline_run003_q_shell_ledger_regression_v2r1.py" and (
            len(payload) != SHELL_LEDGER_REGRESSION_BYTES
            or identities[name] != SHELL_LEDGER_REGRESSION_SHA256
        ):
            fail("frozen shell-ledger regression source identity differs")
    launcher_template = source(HERE / "run003_q_launch_once_v2r1.template.py")
    rendered = (
        launcher_template.replace(b"@@DRIVER_BYTES@@", b"1")
        .replace(b"@@DRIVER_SHA256@@", b"0" * 64)
        .replace(b"@@PACKAGE_BYTES@@", b"1")
        .replace(b"@@PACKAGE_SHA256@@", b"0" * 64)
    )
    compile(rendered, "rendered-launcher-template", "exec")
    identities["run003_q_launch_once_v2r1.template.py"] = sha256(launcher_template)
    for name in ("run003_q_qualify_v2.sh", "run003_q_one_connection_driver_v2r1.template.sh"):
        payload = source(HERE / name)
        run_local([str(GIT_BASH), "--noprofile", "--norc", "-n", str(HERE / name)])
        identities[name] = sha256(payload)
    return identities


def verify_function_guard() -> None:
    command = (
        "die() { :; }; "
        "[[ \"$(declare -F)\" == 'declare -f die' ]] || exit 41; "
        "other() { :; }; "
        "[[ \"$(declare -F)\" != 'declare -f die' ]] || exit 42"
    )
    run_local([str(GIT_BASH), "--noprofile", "--norc", "-c", command])


def launcher_ast_audit() -> None:
    payload = source(HERE / "run003_q_launch_once_v2r1.template.py")
    rendered = (
        payload.replace(b"@@DRIVER_BYTES@@", b"1")
        .replace(b"@@DRIVER_SHA256@@", b"0" * 64)
        .replace(b"@@PACKAGE_BYTES@@", b"1")
        .replace(b"@@PACKAGE_SHA256@@", b"0" * 64)
    )
    tree = ast.parse(rendered)
    popens = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "subprocess"
        and node.func.attr == "Popen"
    ]
    communicates = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "communicate"
    ]
    input_calls = [node for node in communicates if any(key.arg == "input" for key in node.keywords)]
    if len(popens) != 1 or len(communicates) != 2 or len(input_calls) != 1:
        fail("launcher one-Popen/timeout-drain communicate topology differs")
    popen_keywords = {keyword.arg: keyword.value for keyword in popens[0].keywords}
    if (
        not popens[0].args
        or not isinstance(popens[0].args[0], ast.Name)
        or popens[0].args[0].id != "argv"
        or not isinstance(popen_keywords.get("shell"), ast.Constant)
        or popen_keywords["shell"].value is not False
    ):
        fail("launcher Popen argv/shell contract differs")
    for stream in ("stdin", "stdout", "stderr"):
        value = popen_keywords.get(stream)
        if (
            not isinstance(value, ast.Attribute)
            or not isinstance(value.value, ast.Name)
            or value.value.id != "subprocess"
            or value.attr != "PIPE"
        ):
            fail(f"launcher Popen {stream} pipe contract differs")
    text = rendered.decode("utf-8")
    for required in (
        'if args.mode == "Audit":',
        '"ConnectionAttempts=1"',
        '"-4"',
        '"ServerAliveInterval=30"',
        '"ServerAliveCountMax=6"',
        '"TCPKeepAlive=yes"',
        '"Compression=no"',
        '"ubuntu@13.60.31.131"',
        'retry_performed": False',
        "RUN003_Q_QUALIFICATION_COMPLETE",
    ):
        if required not in text:
            fail(f"launcher transport contract is absent: {required}")
    if re.search(r"subprocess[.](?:run|check_call|check_output|call)\s*[(]", text):
        fail("launcher contains an additional subprocess entry point")
    if "time.monotonic" in text or "wall_elapsed_seconds" in text or "import time" in text:
        fail("launcher retains forbidden duration measurement")
    if "sys.stdout.buffer.write(stdout)" in text or "sys.stderr.buffer.write(stderr)" in text:
        fail("launcher dumps remote terminal frames instead of a concise result")
    if "--foreground" in text:
        fail("remote timeout permits descendant escape via --foreground")
    exact_remote = (
        '"PATH=/usr/bin:/bin /usr/bin/timeout --signal=TERM --kill-after=15s 3600s "'
    )
    if exact_remote not in text:
        fail("remote process-group timeout contract differs")
    audit_branch = text.index('if args.mode == "Audit":')
    started = text.index("started_utc = utc_now()")
    intent_built = text.index("intent = canonical(", started)
    intent_validated = text.index("validate_launch_intent(intent", intent_built)
    intent_published = text.index("publish(INTENT, intent)", intent_validated)
    intent_chmod = text.index("os.chmod(INTENT, stat.S_IREAD)", intent_published)
    popen = text.index("process = subprocess.Popen(", intent_chmod)
    if not (
        audit_branch
        < started
        < intent_built
        < intent_validated
        < intent_published
        < intent_chmod
        < popen
    ):
        fail("launch-intent claim/Audit/Popen order differs")
    for required, count in (
        ("publish(INTENT, intent)", 1),
        ("validate_launch_intent(intent", 1),
        ('for output in (INTENT, CAPTURE, RETRIEVED_Q, RETRIEVED_RAW):', 1),
    ):
        if text.count(required) != count:
            fail(f"launch-intent structural cardinality differs: {required}")
    for forbidden in (
        "INTENT.unlink",
        "os.unlink(INTENT",
        "os.remove(INTENT",
        "os.replace(INTENT",
        "os.rename(INTENT",
    ):
        if forbidden in text:
            fail(f"launcher can remove/replace launch intent: {forbidden}")


def unquoted_background_operators(text: str) -> list[int]:
    """Return unquoted standalone shell '&' operators (never the '&&' token)."""
    result: list[int] = []
    quote: str | None = None
    escaped = False
    comment = False
    for index, character in enumerate(text):
        if comment:
            if character == "\n":
                comment = False
            continue
        if escaped:
            escaped = False
            continue
        if quote == "'":
            if character == "'":
                quote = None
            continue
        if quote == '"':
            if character == "\\":
                escaped = True
            elif character == '"':
                quote = None
            continue
        if character == "\\":
            escaped = True
        elif character in ("'", '"'):
            quote = character
        elif character == "#" and (index == 0 or text[index - 1].isspace()):
            comment = True
        elif character == "&":
            previous = text[index - 1] if index else ""
            following = text[index + 1] if index + 1 < len(text) else ""
            if (
                previous not in ("&", ">", "<")
                and following not in ("&", ">")
            ):
                result.append(index)
    if quote is not None or escaped:
        fail("driver shell lexical state is unterminated")
    return result


def qualifier_scope_audit() -> None:
    qualifier = source(HERE / "run003_q_qualify_v2.sh").decode("utf-8")
    driver = source(HERE / "run003_q_one_connection_driver_v2r1.template.sh").decode("utf-8")
    for required in (
        "set -o noclobber",
        "[[ \"$(declare -F)\" == 'declare -f die' ]]",
        "create-control --path \"${CONTROL}\"",
        "bind-ledger",
        "secure_git clone",
        "secure_git -C \"${REPO}\" rev-parse",
        "secure_git -C \"${REPO}\" status",
        "assert_absent \"${REPO}/tmp\"",
        "mkdir -m 0700 -- \"${REPO}/tmp\"",
        "run_logged bash-syntax 0 /usr/bin/bash -n",
        "RUN003_Q_QUALIFICATION_COMPLETE",
    ):
        if qualifier.count(required) != 1:
            fail(f"qualifier required contract cardinality differs: {required}")
    if re.search(r">\s*\"?\$\{CONTROL\}", qualifier):
        fail("qualifier creates CONTROL with plain shell redirection")
    if re.search(
        r'^\s*(?:"?\$\{CSLC\}"?|cslc)(?:\s|$)', qualifier, re.MULTILINE
    ):
        fail("qualifier appears to invoke cslc")
    if "commands_m4_sparse_multicast_run003.sh\"\n" not in qualifier:
        fail("exact wrapper bash-syntax target is absent")
    for forbidden in ("--compile", "--run-only", "--fabric"):
        if forbidden in qualifier:
            fail(f"qualifier contains forbidden execution token: {forbidden}")
    prewrite = driver.index("# This mkdir is deliberately the first remote filesystem write.")
    for required in (
        '[[ ! -e "${RUN003_CLAIM}" && ! -L "${RUN003_CLAIM}" ]]',
        '[[ ! -e "${CONTROL}" && ! -L "${CONTROL}" ]]',
        '[[ ! -e "${NAMESPACE}" && ! -L "${NAMESPACE}" ]]',
    ):
        if driver.find(required, 0, prewrite) < 0:
            fail(f"driver pre-write absence check is absent: {required}")
    if driver.find('export TMPDIR="${NAMESPACE}"', prewrite) < 0:
        fail("driver does not confine heredoc temporaries to the new namespace")
    if 'TMPDIR="${NAMESPACE}" \\\n  /usr/bin/bash --noprofile --norc "${QUALIFIER}"' not in driver:
        fail("driver does not preserve namespace TMPDIR across terminal env-i")
    if unquoted_background_operators(driver):
        fail("driver contains an actual unquoted background-control operator")
    for safe in (
        "left && right\n",
        "command >/dev/null 2>&1\n",
        "printf '%s' 'literal & value'\n",
        "# ignored & background token\n",
    ):
        if unquoted_background_operators(safe):
            fail("background lexer rejected a safe shell construct")
    for unsafe in ("command &\n", "command& next\n"):
        if len(unquoted_background_operators(unsafe)) != 1:
            fail("background lexer accepted an actual background operator")
    for forbidden in ("ssh", "scp", "curl", "wget", "nohup"):
        if re.search(rf"(?m)^\s*(?:/[^\s]*/)?{forbidden}(?:\s|$)", driver):
            fail(f"driver contains forbidden executable command: {forbidden}")


def fresh_path_and_semantic_invariants(artifact_tools: Any) -> None:
    qualifier = source(HERE / "run003_q_qualify_v2.sh").decode("ascii")
    driver = source(HERE / "run003_q_one_connection_driver_v2r1.template.sh").decode(
        "ascii"
    )
    tools_text = source(HERE / "run003_q_artifact_tools_v2.py").decode("ascii")
    launcher = source(HERE / "run003_q_launch_once_v2r1.template.py").decode("ascii")
    builder = source(HERE / "build_run003_q_package_v2r1.py").decode("ascii")
    if artifact_tools.QUALIFICATION_NAMESPACE != V2_NAMESPACE:
        fail("artifact-tools v2 namespace protocol literal differs")
    if artifact_tools.CONTROL_PATH.as_posix() != V2_CONTROL:
        fail("artifact-tools v2 control protocol literal differs")
    if (
        artifact_tools.CONTROL_PAYLOAD
        != b"waferqeq-run003-contained-home-control-f388c71ceaf0-v2\n"
    ):
        fail("artifact-tools v2 control payload differs")
    for text, label in (
        (qualifier, "qualifier"),
        (driver, "driver"),
        (tools_text, "artifact-tools"),
    ):
        if V2_NAMESPACE not in text or V2_CONTROL not in text:
            fail(f"fresh namespace/control identity is absent: {label}")
    if "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v1" in qualifier:
        fail("qualifier retains the consumed v1 namespace")
    if "/home/ubuntu/waferqeq-run003-unbound-control-ee74a8e959cc.txt" in qualifier:
        fail("qualifier retains the consumed v1 control")
    if "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v1" in tools_text:
        fail("artifact-tools retains the consumed v1 namespace")
    if "/home/ubuntu/waferqeq-run003-unbound-control-ee74a8e959cc.txt" in tools_text:
        fail("artifact-tools retains the consumed v1 control")
    for required in (
        "readonly PRIOR_NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v1'",
        "readonly PRIOR_PACKAGE_BYTES='37386240'",
        "readonly PRIOR_PACKAGE_SHA256='9de47f8c9f1fc189a08e0d5ae7865eb37dafbc3409dedf30ab56aa38ada0c3ab'",
        'for prior_absent in "${PRIOR_Q}" "${PRIOR_RAW}" "${PRIOR_CONTROL}" "${PRIOR_RESULTS}"; do',
    ):
        if driver.count(required) != 1:
            fail(f"driver attempt-v1 preservation check differs: {required}")
    if 'readonly PACKAGE="${NAMESPACE}/wafer-qeq-run003-q-package-ee74a8e959cc-v2r1.tar"' not in driver:
        fail("active driver package is not confined to the v2 namespace under its v2r1 name")
    for forbidden in (
        '>"${PRIOR',
        '>>"${PRIOR',
        'chmod 0400 -- "${PRIOR',
        'mkdir -m 0700 -- "${PRIOR',
        'tar --extract --file "${PRIOR',
        'cp -- "${PRIOR',
        'mv -- "${PRIOR',
        'rm -- "${PRIOR',
        'touch -- "${PRIOR',
        'truncate -- "${PRIOR',
        'tee "${PRIOR',
    ):
        if forbidden in driver:
            fail(f"driver can write below preserved attempt-v1 paths: {forbidden}")
    for required in (
        'PACKAGE_SCHEMA = "waferqeq.m4-run003-q-package-manifest.v1"',
        'RAW_SCHEMA = "waferqeq.m4-run003-q-raw-evidence-manifest.v1"',
        'RAW_PREFIX = "run003-q-raw-evidence-v1"',
    ):
        if tools_text.count(required) != 1:
            fail(f"semantic-v1 artifact invariant differs: {required}")
    for required in (
        'DRIVER = HERE / "run003_q_one_connection_driver_v2r1.materialized.sh"',
        'PACKAGE = HERE / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r1.tar"',
        'KNOWN_HOSTS = HERE / "run003_q_known_hosts_v2r1"',
        'PRIOR_CAPTURE = HERE / "run003_q_launch_capture_attempt-v1.preserved.json"',
        'Q_SCHEMA = "waferqeq.m4-sparse-multicast-run003-preactivation"',
        'RAW_SCHEMA = "waferqeq.m4-run003-q-raw-evidence-manifest.v1"',
        'RAW_PREFIX = "run003-q-raw-evidence-v1"',
        'INTENT = HERE / "run003_q_launch_intent_v2r1.json"',
        'CAPTURE = HERE / "run003_q_launch_capture_v2r1.json"',
        'RETRIEVED_Q = HERE / "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2r1.json"',
        'RETRIEVED_RAW = HERE / "m4-run003-preactivation-raw-evidence-v1.retrieved-v2r1.tar.gz"',
    ):
        if launcher.count(required) != 1:
            fail(f"launcher v2/semantic-v1 invariant differs: {required}")
    for required in (
        'readonly Q="${NAMESPACE}/m4_sparse_multicast_run003_preactivation_v1.json"',
        'readonly RAW_ARCHIVE="${NAMESPACE}/m4-run003-preactivation-raw-evidence-v1.tar.gz"',
        'readonly PACKAGE_TOOLS="${SCRIPT_DIR}/run003_q_artifact_tools_v2.py"',
        'readonly RECORD_BUILDER="${SCRIPT_DIR}/run003_q_record_builder_v2.py"',
        'readonly CONTAINER_PROBE_SOURCE="${SCRIPT_DIR}/run003_q_container_probe_v2.py"',
    ):
        if qualifier.count(required) != 1:
            fail(f"canonical qualification output invariant differs: {required}")
    for required in (
        'BUNDLE = HERE / "wafer-qeq-run003-governance-ee74a8e959cc-v2r1.bundle"',
        'PACKAGE = HERE / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r1.tar"',
        'Input("scripts/run003_q_qualify_v2.sh", HERE / "run003_q_qualify_v2.sh", 0o400)',
        'Input("scripts/run003_q_container_probe_v2.py", HERE / "run003_q_container_probe_v2.py", 0o400)',
        'Input("scripts/run003_q_record_builder_v2.py", HERE / "run003_q_record_builder_v2.py", 0o400)',
        'Input("scripts/run003_q_artifact_tools_v2.py", HERE / "run003_q_artifact_tools_v2.py", 0o400)',
    ):
        if builder.count(required) != 1:
            fail(f"v2 package/member naming invariant differs: {required}")
    for forbidden in (
        "run003_q_launch_capture_attempt-v1.preserved.json",
        "run003_q_attempt-v1_failure_closure_v2.json",
        "preserve_run003_q_attempt_v1_failure_v2r1.py",
    ):
        if forbidden in builder:
            fail(f"local attempt-v1 closure leaked into qualification package: {forbidden}")


def ensure_file(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        if path.is_symlink() or path.read_bytes() != payload:
            fail(f"preserved fixture differs: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        if output.write(payload) != len(payload):
            fail(f"short fixture write: {path}")


def build_fixture(root: Path) -> None:
    member = root / "scripts/probe.py"
    ensure_file(member, b"probe\n")
    mode = stat.S_IMODE(member.lstat().st_mode)
    manifest = canonical(
        {
            "governance_commit": GOVERNANCE_COMMIT,
            "members": [
                {
                    "bytes": 6,
                    "mode": f"{mode:04o}",
                    "path": "scripts/probe.py",
                    "sha256": sha256(b"probe\n"),
                }
            ],
            "schema": "waferqeq.m4-run003-q-package-manifest.v1",
            "status": "sealed-offline-package",
            "version": 1,
        }
    )
    ensure_file(root / "package-manifest.json", manifest)


def package_record(root: Path, relative: str, payload: bytes) -> dict[str, object]:
    path = root / Path(relative)
    ensure_file(path, payload)
    return {
        "bytes": len(payload),
        "mode": f"{stat.S_IMODE(path.lstat().st_mode):04o}",
        "path": relative.replace("\\", "/"),
        "sha256": sha256(payload),
    }


def package_manifest(records: list[dict[str, object]], **updates: object) -> bytes:
    value: dict[str, object] = {
        "governance_commit": GOVERNANCE_COMMIT,
        "members": records,
        "schema": "waferqeq.m4-run003-q-package-manifest.v1",
        "status": "sealed-offline-package",
        "version": 1,
    }
    value.update(updates)
    return canonical(value)


def expect_artifact_rejection(tools: Any, root: Path, label: str) -> None:
    try:
        tools.validate_package(root)
    except tools.ArtifactError:
        return
    fail(f"package validator accepted adversarial fixture: {label}")


def package_validator_matrix(tools: Any) -> int:
    fixtures = HERE / "offline-adversarial-fixtures-v2"
    valid = fixtures / "valid"
    build_fixture(valid)
    tools.validate_package(valid)

    cases = 0

    extra_directory = fixtures / "extra-directory"
    build_fixture(extra_directory)
    (extra_directory / "unexpected-empty-directory").mkdir(parents=True, exist_ok=True)
    expect_artifact_rejection(tools, extra_directory, "extra-directory")
    cases += 1

    extra_file = fixtures / "extra-file"
    build_fixture(extra_file)
    ensure_file(extra_file / "unexpected.bin", b"unexpected\n")
    expect_artifact_rejection(tools, extra_file, "extra-file")
    cases += 1

    linked = fixtures / "hard-link"
    build_fixture(linked)
    link = linked / "unexpected-link"
    linked_member = linked / "scripts/probe.py"
    if not link.exists() and not link.is_symlink():
        os.link(linked_member, link)
    if not link.exists() or not os.path.samefile(link, linked_member):
        fail("preserved hard-link adversarial fixture differs")
    expect_artifact_rejection(tools, linked, "hard-link")
    cases += 1

    payload_mismatch = fixtures / "payload-mismatch"
    actual = b"tampered\n"
    actual_record = package_record(payload_mismatch, "scripts/probe.py", actual)
    claimed = dict(actual_record)
    claimed["bytes"] = len(b"probe\n")
    claimed["sha256"] = sha256(b"probe\n")
    ensure_file(payload_mismatch / "package-manifest.json", package_manifest([claimed]))
    expect_artifact_rejection(tools, payload_mismatch, "payload-mismatch")
    cases += 1

    mode_mismatch = fixtures / "mode-mismatch"
    wrong_mode = package_record(mode_mismatch, "scripts/probe.py", b"probe\n")
    wrong_mode["mode"] = "0000"
    ensure_file(mode_mismatch / "package-manifest.json", package_manifest([wrong_mode]))
    expect_artifact_rejection(tools, mode_mismatch, "mode-mismatch")
    cases += 1

    missing = fixtures / "missing-member"
    missing.mkdir(parents=True, exist_ok=True)
    missing_record = {
        "bytes": 6,
        "mode": "0400",
        "path": "scripts/probe.py",
        "sha256": sha256(b"probe\n"),
    }
    ensure_file(missing / "package-manifest.json", package_manifest([missing_record]))
    expect_artifact_rejection(tools, missing, "missing-member")
    cases += 1

    unsafe = fixtures / "unsafe-member"
    unsafe.mkdir(parents=True, exist_ok=True)
    unsafe_record = dict(missing_record)
    unsafe_record["path"] = "../escape"
    ensure_file(unsafe / "package-manifest.json", package_manifest([unsafe_record]))
    expect_artifact_rejection(tools, unsafe, "unsafe-member")
    cases += 1

    duplicate = fixtures / "duplicate-member"
    duplicate_record = package_record(duplicate, "scripts/probe.py", b"probe\n")
    ensure_file(
        duplicate / "package-manifest.json",
        package_manifest([duplicate_record, dict(duplicate_record)]),
    )
    expect_artifact_rejection(tools, duplicate, "duplicate-member")
    cases += 1

    unsorted = fixtures / "unsorted-members"
    first = package_record(unsorted, "a.txt", b"a\n")
    second = package_record(unsorted, "b.txt", b"b\n")
    ensure_file(unsorted / "package-manifest.json", package_manifest([second, first]))
    expect_artifact_rejection(tools, unsorted, "unsorted-members")
    cases += 1

    extra_key = fixtures / "extra-manifest-key"
    extra_key_record = package_record(extra_key, "scripts/probe.py", b"probe\n")
    ensure_file(
        extra_key / "package-manifest.json",
        package_manifest([extra_key_record], unexpected=False),
    )
    expect_artifact_rejection(tools, extra_key, "extra-manifest-key")
    cases += 1

    bool_version = fixtures / "bool-version"
    bool_version_record = package_record(bool_version, "scripts/probe.py", b"probe\n")
    ensure_file(
        bool_version / "package-manifest.json",
        package_manifest([bool_version_record], version=True),
    )
    expect_artifact_rejection(tools, bool_version, "bool-version")
    cases += 1

    bool_bytes = fixtures / "bool-bytes"
    bool_bytes_record = package_record(bool_bytes, "one.bin", b"x")
    bool_bytes_record["bytes"] = True
    ensure_file(bool_bytes / "package-manifest.json", package_manifest([bool_bytes_record]))
    expect_artifact_rejection(tools, bool_bytes, "bool-bytes")
    cases += 1

    noncanonical = fixtures / "noncanonical-manifest"
    noncanonical_record = package_record(noncanonical, "scripts/probe.py", b"probe\n")
    pretty = json.dumps(
        json.loads(package_manifest([noncanonical_record]).decode("ascii")), indent=2
    ).encode("ascii") + b"\n"
    ensure_file(noncanonical / "package-manifest.json", pretty)
    expect_artifact_rejection(tools, noncanonical, "noncanonical-manifest")
    cases += 1

    return cases


def artifact_adversarial_audit() -> None:
    tools = load("_offline_artifact_tools", HERE / "run003_q_artifact_tools_v2.py")
    valid_nested = b'{"left":{"same":1},"right":{"same":2}}\n'
    if tools.strict_canonical_json(valid_nested, label="nested repeated key") != {
        "left": {"same": 1}, "right": {"same": 2}
    }:
        fail("per-object repeated-key positive test differs")
    for label, payload in (
        ("duplicate", b'{"same":1,"same":2}\n'),
        ("nonfinite", b'{"value":NaN}\n'),
    ):
        try:
            tools.strict_canonical_json(payload, label=label)
        except tools.ArtifactError:
            pass
        else:
            fail(f"strict JSON negative test was accepted: {label}")

    if package_validator_matrix(tools) != 13:
        fail("package validator adversarial matrix cardinality differs")
    tools_source = source(HERE / "run003_q_artifact_tools_v2.py")
    if b"stat.S_ISLNK(metadata.st_mode)" not in tools_source:
        fail("package validator symlink rejection branch is absent")

    # Exercise the newly required raw control-after evidence as the only
    # missing member.  The builder must fail before it claims an output path.
    raw_fixture = HERE / "offline-adversarial-raw-v1"
    for relative in sorted(tools.RAW_REQUIRED_RELATIVES - {"records/control-after.json"}):
        ensure_file(raw_fixture / Path(relative), b"fixture\n")
    raw_output = HERE / "offline-adversarial-raw-missing-control-after-v1.tar.gz"
    if raw_output.exists() or raw_output.is_symlink():
        fail("raw missing-control-after fixture unexpectedly has an output")
    try:
        tools.build_raw_archive(raw_fixture, raw_output)
    except tools.ArtifactError as exc:
        if "control-after.json" not in str(exc):
            fail("raw missing-control-after rejection reason differs")
    else:
        fail("raw archive builder accepted missing control-after evidence")
    if raw_output.exists() or raw_output.is_symlink():
        fail("raw missing-control-after rejection created an output")


def expect_exception(exception_type: type[BaseException], action: Any, label: str) -> None:
    try:
        action()
    except exception_type:
        return
    fail(f"adversarial mutation was accepted: {label}")


def materializer_regeneration_audit() -> Any:
    driver_tools = load(
        "_offline_synthetic_driver_materializer", HERE / "materialize_run003_q_driver_v2r1.py"
    )
    launcher_tools = load(
        "_offline_synthetic_launcher_materializer", HERE / "materialize_run003_q_launcher_v2r1.py"
    )
    fixture = HERE / "offline-regeneration-fixtures-v2r1-final"
    driver_template = source(HERE / "run003_q_one_connection_driver_v2r1.template.sh")
    launcher_template = source(HERE / "run003_q_launch_once_v2r1.template.py")
    package = b"offline-synthetic-package-v1\x00\xff\n"
    driver = driver_tools.render(driver_template, package)
    if driver_tools.recover(driver) != package:
        fail("synthetic driver reverse reconstruction differs")
    exact_driver_path = fixture / "exact-driver.sh"
    corrupt_driver_path = fixture / "corrupt-driver.sh"
    package_path = fixture / "package.bin"
    driver_template_path = fixture / "driver-template.sh"
    ensure_file(driver_template_path, driver_template)
    ensure_file(package_path, package)
    ensure_file(exact_driver_path, driver)
    corrupted_driver = driver.replace(b"set -euo pipefail", b"set +euo pipefail", 1)
    if corrupted_driver == driver:
        fail("synthetic driver mutation was not applied")
    ensure_file(corrupt_driver_path, corrupted_driver)
    driver_tools.TEMPLATE = driver_template_path
    driver_tools.PACKAGE = package_path
    driver_tools.DRIVER = exact_driver_path
    driver_tools.audit()
    driver_tools.DRIVER = corrupt_driver_path
    expect_exception(driver_tools.MaterializeError, driver_tools.audit, "whole-driver mutation")

    launcher = launcher_tools.render(launcher_template, driver, package)
    compile(launcher, "synthetic-exact-launcher", "exec")
    exact_launcher_path = fixture / "exact-launcher.py"
    corrupt_launcher_path = fixture / "corrupt-launcher.py"
    launcher_template_path = fixture / "launcher-template.py"
    ensure_file(launcher_template_path, launcher_template)
    ensure_file(exact_launcher_path, launcher)
    corrupted_launcher = launcher.replace(b"Audit or perform", b"audit or perform", 1)
    if corrupted_launcher == launcher:
        fail("synthetic launcher mutation was not applied")
    ensure_file(corrupt_launcher_path, corrupted_launcher)
    launcher_tools.TEMPLATE = launcher_template_path
    launcher_tools.DRIVER = exact_driver_path
    launcher_tools.PACKAGE = package_path
    launcher_tools.LAUNCHER = exact_launcher_path
    launcher_tools.audit()
    launcher_tools.LAUNCHER = corrupt_launcher_path
    expect_exception(launcher_tools.MaterializeError, launcher_tools.audit, "whole-launcher mutation")
    return load("_offline_synthetic_launcher", exact_launcher_path)


def launcher_adversarial_audit(launcher: Any, artifact_tools: Any) -> int:
    if launcher.RAW_REQUIRED_RELATIVES != artifact_tools.RAW_REQUIRED_RELATIVES:
        fail("launcher/raw-builder required evidence inventories differ")
    if len(launcher.Q_AUTHORITY_KEYS) != 16 or len(launcher.Q_OBSERVATION_KEYS) != 9:
        fail("launcher exact false-key cardinalities differ")

    q: dict[str, object] = {
        "authority": {key: False for key in launcher.Q_AUTHORITY_KEYS},
        "claim_boundary": {},
        "host": {},
        "inputs": {},
        "observations": {key: False for key in launcher.Q_OBSERVATION_KEYS},
        "qualification": {},
        "recorded_utc": "2026-09-03T12:00:00Z",
        "schema": launcher.Q_SCHEMA,
        "source": {"governance_commit": GOVERNANCE_COMMIT},
        "status": launcher.Q_STATUS,
        "version": 1,
    }
    q_payload = launcher.canonical(q)
    launcher.validate_q(q_payload)
    cases = 0
    for section, keys in (
        ("authority", launcher.Q_AUTHORITY_KEYS),
        ("observations", launcher.Q_OBSERVATION_KEYS),
    ):
        for key in keys:
            mutated = json.loads(q_payload.decode("ascii"))
            mutated[section][key] = True
            expect_exception(
                launcher.LaunchError,
                lambda value=mutated: launcher.validate_q(launcher.canonical(value)),
                f"{section}.{key}=true",
            )
            cases += 1
    for label, mutate in (
        ("authority-extra", lambda value: value["authority"].__setitem__("extra", False)),
        ("observation-extra", lambda value: value["observations"].__setitem__("extra", False)),
        ("bool-version", lambda value: value.__setitem__("version", True)),
        ("wrong-date", lambda value: value.__setitem__("recorded_utc", "2026-09-04T00:00:00Z")),
    ):
        mutated = json.loads(q_payload.decode("ascii"))
        mutate(mutated)
        expect_exception(
            launcher.LaunchError,
            lambda value=mutated: launcher.validate_q(launcher.canonical(value)),
            label,
        )
        cases += 1

    raw_payload = b"synthetic-raw-evidence\n"
    q_sha = sha256(q_payload)
    raw_sha = sha256(raw_payload)
    stdout = (
        b"RUN003_Q_PAYLOAD_BEGIN\n"
        + f"Q_BYTES={len(q_payload)}\nQ_SHA256={q_sha}\nQ_BASE64=".encode("ascii")
        + base64.b64encode(q_payload)
        + b"\nRUN003_Q_PAYLOAD_END\n"
        + b"RUN003_Q_RAW_EVIDENCE_BEGIN\n"
        + f"RAW_BYTES={len(raw_payload)}\nRAW_SHA256={raw_sha}\nRAW_BASE64=".encode("ascii")
        + base64.b64encode(raw_payload)
        + b"\nRUN003_Q_RAW_EVIDENCE_END\n"
        + (
            "RUN003_Q_QUALIFICATION_PASS "
            f"governance={GOVERNANCE_COMMIT} q={len(q_payload)}:{q_sha} "
            f"raw={len(raw_payload)}:{raw_sha} retry=false compiler=false simulator=false\n"
        ).encode("ascii")
        + launcher.TERMINAL_MARKER
    )
    launcher.validate_stdout_grammar(stdout, q_payload, raw_payload)
    if launcher.extract_frame(stdout, kind="q") != q_payload:
        fail("exact Q terminal-frame extraction differs")
    if launcher.extract_frame(stdout, kind="raw") != raw_payload:
        fail("exact raw terminal-frame extraction differs")
    if not launcher.transport_completed(stdout, 0, False):
        fail("exact terminal completion grammar was not recognized")
    for label, mutated in (
        ("stdout-prefix", b"unexpected\n" + stdout),
        ("stdout-suffix", stdout + b"unexpected\n"),
        ("stdout-byte", stdout.replace(b"retry=false", b"retry=true", 1)),
    ):
        expect_exception(
            launcher.LaunchError,
            lambda value=mutated: launcher.validate_stdout_grammar(value, q_payload, raw_payload),
            label,
        )
        cases += 1
    capture = launcher.strict_json(
        launcher.capture_payload(
            argv=["ssh"],
            identities={},
            driver=b"driver\n",
            stdout=stdout,
            stderr=b"nonempty",
            exit_code=0,
            started_utc="2026-09-03T12:00:00Z",
            ended_utc="2026-09-03T12:00:01Z",
            timed_out=False,
            terminal={"errors": [], "q": None, "raw": None, "raw_manifest": None},
        ),
        label="synthetic nonempty-stderr capture",
    )
    if capture.get("status") != "ssh-completed-failure":
        fail("nonempty SSH stderr was accepted as successful evidence")
    cases += 1

    argv = launcher.ssh_argv()
    for required in (
        "-4",
        "ConnectionAttempts=1",
        "ServerAliveInterval=30",
        "ServerAliveCountMax=6",
        "TCPKeepAlive=yes",
        "Compression=no",
    ):
        if argv.count(required) != 1:
            fail(f"synthetic launcher SSH argv differs: {required}")
    if (
        "--foreground" in launcher.REMOTE_COMMAND
        or not launcher.REMOTE_COMMAND.startswith("/usr/bin/env -i ")
        or launcher.REMOTE_COMMAND.index("/usr/bin/env -i")
        > launcher.REMOTE_COMMAND.index("/usr/bin/timeout")
    ):
        fail("remote timeout/env process-group contract differs")
    return cases


def source_construction_audit() -> None:
    builder = source(HERE / "build_run003_q_package_v2r1.py").decode("utf-8")
    for required, count in (
        ('"pack.threads=1"', 1),
        ('"bundle", "create", "-", f"refs/heads/{BRANCH}", text=False', 1),
        ("write_new(BUNDLE, rendered_bundle)", 1),
        ('git("bundle", "list-heads", str(BUNDLE))', 1),
        ("render_bundle() != bundle_payload", 2),
    ):
        if builder.count(required) != count:
            fail(f"package exact/O_EXCL construction contract differs: {required}")
    if 'git("bundle", "create", str(BUNDLE)' in builder:
        fail("package builder allows Git to claim/overwrite the bundle path")


def sealed_audit() -> dict[str, object]:
    package_builder = load("_offline_package_builder", HERE / "build_run003_q_package_v2r1.py")
    driver_materializer = load("_offline_driver_materializer", HERE / "materialize_run003_q_driver_v2r1.py")
    launcher_materializer = load("_offline_launcher_materializer", HERE / "materialize_run003_q_launcher_v2r1.py")
    package = package_builder.audit()
    driver = driver_materializer.audit()
    launcher = launcher_materializer.audit()
    artifact_tools = load(
        "_offline_sealed_artifact_tools", HERE / "run003_q_artifact_tools_v2.py"
    )
    bindpath_regression = load(
        "_offline_sealed_bindpath_regression",
        HERE / "offline_run003_q_bindpath_regression_v2r1.py",
    )
    bindpath = bindpath_regression.whole_driver_mock_progression(artifact_tools)
    shell_ledger_regression = load(
        "_offline_sealed_shell_ledger_regression",
        HERE / "offline_run003_q_shell_ledger_regression_v2r1.py",
    )
    shell_ledger = shell_ledger_regression.sealed_regression()
    preserver = load(
        "_offline_sealed_failure_preserver",
        HERE / "preserve_run003_q_attempt_v1_failure_v2r1.py",
    )
    preserved_failure = preserver.audit()
    final_launcher_path = HERE / "run003_q_launch_once_v2r1.final.py"
    final_launcher_payload = source(final_launcher_path)
    compile(final_launcher_payload, str(final_launcher_path), "exec")
    module = load("_offline_final_launcher", final_launcher_path)
    original = module.subprocess.Popen

    def forbidden_popen(*_args: object, **_kwargs: object) -> None:
        fail("launcher Audit attempted to start a process")

    module.subprocess.Popen = forbidden_popen
    try:
        audited_driver, _identities, _argv = module.audit()
    finally:
        module.subprocess.Popen = original
    if sha256(audited_driver) != driver["driver"]["sha256"]:
        fail("final launcher and driver materializer disagree")
    for output in (module.INTENT, module.CAPTURE, module.RETRIEVED_Q, module.RETRIEVED_RAW):
        if output.exists() or output.is_symlink():
            fail(f"launch output already exists: {output}")
    return {
        "bindpath": bindpath,
        "driver": driver,
        "launcher": launcher,
        "package": package,
        "preserved_attempt_v1_failure": preserved_failure,
        "shell_ledger": shell_ledger,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("Source", "Sealed"), default="Sealed")
    args = parser.parse_args()
    frozen_v2_before = frozen_v2_snapshot()
    repository_before = verify_repository()
    identities = compile_sources()
    qualifier_delta = exact_qualifier_delta()
    verify_function_guard()
    launcher_ast_audit()
    qualifier_scope_audit()
    source_construction_audit()
    artifact_adversarial_audit()
    synthetic_launcher = materializer_regeneration_audit()
    artifact_tools = load(
        "_offline_artifact_tools_crosscheck", HERE / "run003_q_artifact_tools_v2.py"
    )
    bindpath_regression = load(
        "_offline_bindpath_regression_crosscheck",
        HERE / "offline_run003_q_bindpath_regression_v2r1.py",
    )
    bindpath_source = bindpath_regression.ledger_regression(
        source(HERE / "run003_q_qualify_v2.sh"), artifact_tools
    )
    if (
        bindpath_source.get("entry_count") != 7
        or bindpath_source.get("per_entry_mode_mutations_rejected")
        != list(range(7))
        or len(bindpath_source.get("negative_classes_rejected", [])) != 8
    ):
        fail("executed bind-path source regression cardinalities differ")
    shell_ledger_regression = load(
        "_offline_shell_ledger_regression_crosscheck",
        HERE / "offline_run003_q_shell_ledger_regression_v2r1.py",
    )
    shell_ledger_source = shell_ledger_regression.ledger_regression(
        source(HERE / "run003_q_qualify_v2.sh")
    )
    if (
        shell_ledger_source.get("process_pattern_count") != 12
        or shell_ledger_source.get("focused_module_count") != 30
        or shell_ledger_source.get("focused_test_result_count") != 667
        or shell_ledger_source.get("negative_count") != 18
        or shell_ledger_source.get("combined_ledger")
        != {
            "bytes": 3_034,
            "sha256": "8933a11f349766209247f0abe4651b23403cdabe7c1acb279aed3e35351f4c25",
        }
    ):
        fail("executed shell-ledger source regression cardinalities/identity differ")
    fresh_path_and_semantic_invariants(artifact_tools)
    preserver = load(
        "_offline_failure_preserver_crosscheck",
        HERE / "preserve_run003_q_attempt_v1_failure_v2r1.py",
    )
    preserved_failure = preserver.audit()
    launcher_cases = launcher_adversarial_audit(synthetic_launcher, artifact_tools)
    result: dict[str, Any] = {
        "network_used": False,
        "phase": args.phase,
        "preserved_frozen_v2": frozen_v2_before,
        "qualifier_delta": qualifier_delta,
        "repository": {"governance_commit": GOVERNANCE_COMMIT, "snapshot": repository_before},
        "source_identities": identities,
        "source_regressions": {
            "bash_syntax": "passed",
            "bindpath": bindpath_source,
            "driver_first_write_boundary": "passed",
            "exact_function_guard": "passed",
            "launcher_one_popen": "passed",
            "launcher_false_authority_observation_mutations_rejected": 25,
            "launcher_total_adversarial_cases": launcher_cases,
            "whole_driver_regeneration": "passed",
            "whole_launcher_regeneration": "passed",
            "nested_repeated_json_key": "accepted",
            "actual_duplicate_json_key": "rejected",
            "nonfinite_json": "rejected",
            "package_validator_adversarial_cases": 13,
            "raw_missing_control_after": "rejected-before-output",
            "preserved_attempt_v1_failure": preserved_failure,
            "shell_ledger": shell_ledger_source,
        },
        "status": "offline-source-audit-passed",
    }
    if args.phase == "Sealed":
        result["sealed"] = sealed_audit()
        result["status"] = "offline-sealed-transport-audit-passed"
    repository_after = verify_repository()
    if repository_after != repository_before:
        fail("tracked repository state changed during offline audit")
    if frozen_v2_snapshot() != frozen_v2_before:
        fail("frozen v2 byte inventory changed during v2r1 audit")
    print(canonical(result).decode("ascii"), end="")


if __name__ == "__main__":
    try:
        main()
    except AuditError as exc:
        raise SystemExit(f"RUN003_Q_OFFLINE_AUDIT_ERROR: {exc}") from exc
