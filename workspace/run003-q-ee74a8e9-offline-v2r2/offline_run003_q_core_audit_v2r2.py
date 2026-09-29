#!/usr/bin/env python3
"""Compact offline source/sealed audit for Run003 qualification v2r2."""

from __future__ import annotations

import argparse
import ast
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
FROZEN_V2R1 = HERE.parent / "run003-q-ee74a8e9-offline-v2r1"
GOVERNANCE_COMMIT = "ee74a8e959ccf388c71ceaf0d1c0242b3cd40ef2"
BRANCH = "agent/m4-sparse-multicast-v2"
GIT_BASH = Path(r"C:\Program Files\Git\usr\bin\bash.exe")
GIT_EXE = Path(r"C:\Program Files\Git\cmd\git.exe")
FROZEN_V2R1_FILE_COUNT = 76
FROZEN_V2R1_MANIFEST_BYTES = 9_431
FROZEN_V2R1_MANIFEST_SHA256 = "a9ff4e211dd8d3623dde5be364f132648f1987b3d4b22ce9912429124baab2fb"
V3_NAMESPACE = "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3"
V3_CONTROL = "/home/ubuntu/waferqeq-run003-unbound-control-c0242b3cd40e.txt"
OUTPUTS = (
    "run003_q_launch_intent_v2r2.json",
    "run003_q_launch_capture_v2r2.json",
    "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2r2.json",
    "m4-run003-preactivation-raw-evidence-v1.retrieved-v2r2.tar.gz",
)
PRESERVED = {
    "run003_q_launch_capture_attempt-v1.preserved-v2r2.json": (
        4_852,
        "d18db293e1ac11f4eca78a1086950f73fa567665af3e21de0d1e749df18da56f",
    ),
    "run003_q_launch_capture_attempt-v2r1.preserved-v2r2.json": (
        3_932,
        "26d3fec4dc3ef9a2776de4a1146c8e2c0969bc2d18ff9aae8d24984043c5f0f8",
    ),
    "run003_q_launch_intent_attempt-v2r1.preserved-v2r2.json": (
        1_790,
        "d837cbdc1e2aa64901bcdaee8b06ab533a6263462450c5b277886923372faf56",
    ),
    "run003_q_v2r1_failure_diagnostic_capture_v1.preserved-v2r2.json": (
        3_072,
        "7b0ee1954537ea6901ba73b51e190e9aea959442336526065c2ceb7288909136",
    ),
}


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


def stable(path: Path, *, label: str, expected_nlink: int | None = 1) -> bytes:
    before = path.lstat()
    if (
        path.is_symlink()
        or not stat.S_ISREG(before.st_mode)
        or (expected_nlink is not None and before.st_nlink != expected_nlink)
    ):
        fail(f"{label} identity differs: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    fields = (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"
    )
    if tuple(getattr(before, name) for name in fields) != tuple(
        getattr(after, name) for name in fields
    ) or len(payload) != before.st_size:
        fail(f"{label} changed while read: {path}")
    return payload


def text_source(path: Path) -> bytes:
    payload = stable(path, label="source")
    if b"\r" in payload or not payload.endswith(b"\n"):
        fail(f"source newline contract differs: {path}")
    return payload


def load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        fail(f"cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def inventory(root: Path) -> dict[str, object]:
    metadata = root.lstat()
    if root.is_symlink() or not stat.S_ISDIR(metadata.st_mode):
        fail(f"inventory root identity differs: {root}")
    entries = list(root.rglob("*"))
    if any(entry.is_symlink() for entry in entries):
        fail(f"inventory root contains a symlink: {root}")
    rows: list[str] = []
    for path in sorted(
        (entry for entry in entries if entry.is_file()),
        key=lambda item: item.relative_to(root).as_posix(),
    ):
        payload = stable(path, label="inventory file", expected_nlink=None)
        rows.append(f"{path.relative_to(root).as_posix()}|{len(payload)}|{sha256(payload)}")
    manifest = ("\n".join(rows) + "\n").encode("utf-8")
    return {
        "file_count": len(rows),
        "manifest_bytes": len(manifest),
        "manifest_sha256": sha256(manifest),
    }


def frozen_v2r1_snapshot() -> dict[str, object]:
    result = inventory(FROZEN_V2R1)
    expected = {
        "file_count": FROZEN_V2R1_FILE_COUNT,
        "manifest_bytes": FROZEN_V2R1_MANIFEST_BYTES,
        "manifest_sha256": FROZEN_V2R1_MANIFEST_SHA256,
    }
    if result != expected:
        fail("preserved v2r1 byte inventory differs")
    return result


def offline_environment() -> dict[str, str]:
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


def run_local(command: list[str], *, cwd: Path = HERE) -> bytes:
    result = subprocess.run(
        command,
        cwd=cwd,
        env=offline_environment(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=180,
        shell=False,
    )
    if result.returncode != 0:
        fail(
            f"offline command failed ({result.returncode}): {command!r}; "
            f"stderr={result.stderr.decode('utf-8', errors='replace')[:1200]!r}"
        )
    return result.stdout


def repository_snapshot() -> dict[str, object]:
    prefix = [
        str(GIT_EXE),
        "-c", "core.hooksPath=/dev/null",
        "-c", "core.fsmonitor=false",
        "-c", "core.untrackedCache=false",
        "-c", "pack.threads=1",
    ]
    head = run_local([*prefix, "rev-parse", "HEAD^{commit}"], cwd=REPOSITORY).decode("ascii").strip()
    branch = run_local([*prefix, "branch", "--show-current"], cwd=REPOSITORY).decode("ascii").strip()
    status = run_local(
        [*prefix, "status", "--porcelain=v1", "--untracked-files=all"], cwd=REPOSITORY
    )
    if head != GOVERNANCE_COMMIT or branch != BRANCH or status:
        fail("sealed repository identity or clean state differs")
    return {"branch": branch, "head": head, "status_sha256": sha256(status)}


def source_audit() -> dict[str, object]:
    python_names = (
        "build_run003_q_package_v2r2.py",
        "materialize_run003_q_driver_v2r2.py",
        "materialize_run003_q_launcher_v2r2.py",
        "offline_run003_q_bindpath_regression_v2r2.py",
        "offline_run003_q_shell_ledger_regression_v2r2.py",
        "offline_run003_q_container_env_delta_regression_v2r2.py",
        "offline_run003_q_core_audit_v2r2.py",
        "run003_q_artifact_tools_v2r2.py",
        "run003_q_container_probe_v2r2.py",
        "run003_q_record_builder_v2r2.py",
    )
    identities: dict[str, dict[str, object]] = {}
    for name in python_names:
        payload = text_source(HERE / name)
        compile(payload, str(HERE / name), "exec")
        identities[name] = {"bytes": len(payload), "sha256": sha256(payload)}
    launcher_template = text_source(HERE / "run003_q_launch_once_v2r2.template.py")
    rendered_launcher = (
        launcher_template.replace(b"@@DRIVER_BYTES@@", b"1")
        .replace(b"@@DRIVER_SHA256@@", b"0" * 64)
        .replace(b"@@PACKAGE_BYTES@@", b"1")
        .replace(b"@@PACKAGE_SHA256@@", b"0" * 64)
    )
    compile(rendered_launcher, "rendered-v2r2-launcher-template", "exec")
    identities["run003_q_launch_once_v2r2.template.py"] = {
        "bytes": len(launcher_template), "sha256": sha256(launcher_template)
    }
    for name in ("run003_q_qualify_v2r2.sh", "run003_q_one_connection_driver_v2r2.template.sh"):
        payload = text_source(HERE / name)
        run_local([str(GIT_BASH), "--noprofile", "--norc", "-n", str(HERE / name)])
        identities[name] = {"bytes": len(payload), "sha256": sha256(payload)}

    env_regression = load(
        "_v2r2_env_regression", HERE / "offline_run003_q_container_env_delta_regression_v2r2.py"
    ).regression()
    artifact_tools = load("_v2r2_artifact_tools", HERE / "run003_q_artifact_tools_v2r2.py")
    bind_module = load(
        "_v2r2_bind_regression", HERE / "offline_run003_q_bindpath_regression_v2r2.py"
    )
    bind_regression = bind_module.ledger_regression(
        text_source(HERE / "run003_q_qualify_v2r2.sh"), artifact_tools
    )
    shell_regression = load(
        "_v2r2_shell_regression", HERE / "offline_run003_q_shell_ledger_regression_v2r2.py"
    ).ledger_regression(text_source(HERE / "run003_q_qualify_v2r2.sh"))
    if (
        bind_regression.get("entry_count") != 7
        or bind_regression.get("per_entry_mode_mutations_rejected") != list(range(7))
        or len(bind_regression.get("negative_classes_rejected", [])) != 8
    ):
        fail("bind-path source regression cardinality differs")
    if (
        shell_regression.get("process_pattern_count") != 12
        or shell_regression.get("focused_module_count") != 30
        or shell_regression.get("focused_test_result_count") != 667
        or shell_regression.get("negative_count") != 18
    ):
        fail("shell-ledger source regression cardinality differs")

    qualifier = text_source(HERE / "run003_q_qualify_v2r2.sh").decode("ascii")
    driver = text_source(HERE / "run003_q_one_connection_driver_v2r2.template.sh").decode("ascii")
    probe = text_source(HERE / "run003_q_container_probe_v2r2.py").decode("ascii")
    prior_failure_preservation = bind_module.prior_failure_preservation_regression(driver)
    if (
        prior_failure_preservation.get("checks_before_first_v3_write") != 19
        or prior_failure_preservation.get("negative_count") != 13
        or prior_failure_preservation.get("status")
        != "exact-prior-v2r1-probe-failure-preservation-passed"
    ):
        fail("prior-v2r1 probe-failure preservation regression differs")
    if qualifier.count(V3_NAMESPACE) != 2 or qualifier.count(V3_CONTROL) != 1:
        fail("qualifier fresh namespace/control cardinality differs")
    if driver.count(V3_NAMESPACE) < 2 or driver.count(V3_CONTROL) != 1:
        fail("driver fresh namespace/control contract differs")
    for required in (
        "HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin",
        "/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin",
        "[[ \"$(id -un)\" == 'ubuntu' ]]",
        "APPTAINERENV_PYTHONDONTWRITEBYTECODE=1",
        "APPTAINERENV_PYTHONNOUSERSITE=1",
        "APPTAINERENV_PYTEST_DISABLE_PLUGIN_AUTOLOAD=1",
    ):
        if required not in qualifier + driver:
            fail(f"outer host/Python environment safeguard is absent: {required}")
    if "APPTAINERENV_USER" in qualifier or "APPTAINERENV_LOGNAME" in qualifier:
        fail("candidate forges USER/LOGNAME through APPTAINERENV")
    if '"USER": "ubuntu"' in probe or '"LOGNAME": "ubuntu"' in probe:
        fail("container probe still requires USER/LOGNAME")
    for required in (
        "readonly PRIOR_V2_NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2'",
        "readonly PRIOR_V2_PACKAGE_SHA256='09da8c05a64d82df0e8b2b1d918254454ad53997f662aa3c46bdede884a6cd50'",
        "readonly PRIOR_V2_CONTROL_SHA256='f1a968834b2a11bc5e90d17a4b38f0f083ed25b98aa5a4996f8bcb91caee22a5'",
        "preserved attempt-v2r1 package SHA-256 differs",
        "preserved attempt-v2r1 control SHA-256 differs",
        'for prior_v2_absent in "${PRIOR_V2_Q}" "${PRIOR_V2_RAW}" "${PRIOR_V2_RESULTS}"; do',
        "verify_prior_v2_probe_file \"${PRIOR_V2_PROBE_STDOUT}\" '0'",
        "verify_prior_v2_probe_file \"${PRIOR_V2_PROBE_STDERR}\" '830'",
        "verify_prior_v2_probe_file \"${PRIOR_V2_PROBE_EXIT}\" '2'",
        '[[ "$(<"${PRIOR_V2_PROBE_EXIT}")" == \'1\' ]]',
        'for prior_v2_probe_absent in "${PRIOR_V2_MOUNT_RECORD}" "${PRIOR_V2_QUALIFIED_OUTPUT}"; do',
        "# This mkdir is deliberately the first remote filesystem write.",
    ):
        if driver.count(required) != 1:
            fail(f"preserved-v2 pre-write contract differs: {required}")
    prewrite = driver.index("# This mkdir is deliberately the first remote filesystem write.")
    if (
        driver.index("for prior_v2_absent") > prewrite
        or driver.index("for prior_v2_probe_absent") > prewrite
    ):
        fail("preserved-v2 checks occur after first v3 write")
    tree = ast.parse(rendered_launcher)
    popens = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "subprocess"
        and node.func.attr == "Popen"
    ]
    other_spawners = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "subprocess"
        and node.func.attr in {"run", "call", "check_call", "check_output"}
    ]
    if len(popens) != 1 or other_spawners:
        fail("launcher one-Popen/no-alternate-spawner contract differs")
    if "--mode\", choices=(\"Audit\", \"Launch\")" not in rendered_launcher.decode("ascii"):
        fail("launcher explicit Audit/Launch mode gate differs")
    for output in OUTPUTS:
        path = HERE / output
        if path.exists() or path.is_symlink():
            fail(f"fresh local output already exists: {path}")
    preserved: dict[str, dict[str, object]] = {}
    for name, (expected_bytes, expected_sha) in PRESERVED.items():
        payload = stable(HERE / name, label="preserved evidence")
        if len(payload) != expected_bytes or sha256(payload) != expected_sha:
            fail(f"preserved evidence identity differs: {name}")
        preserved[name] = {"bytes": len(payload), "sha256": sha256(payload)}
    return {
        "bindpath": bind_regression,
        "container_environment_delta": env_regression,
        "network_used": False,
        "prior_failure_preservation": prior_failure_preservation,
        "preserved_evidence": preserved,
        "shell_ledger": shell_regression,
        "source_identities": identities,
        "status": "offline-v2r2-source-audit-passed",
    }


def sealed_audit() -> dict[str, object]:
    package_builder = load("_v2r2_package_builder", HERE / "build_run003_q_package_v2r2.py")
    driver_tools = load("_v2r2_driver_tools", HERE / "materialize_run003_q_driver_v2r2.py")
    launcher_tools = load("_v2r2_launcher_tools", HERE / "materialize_run003_q_launcher_v2r2.py")
    package = package_builder.audit()
    driver = driver_tools.audit()
    launcher = launcher_tools.audit()
    artifact_tools = load("_v2r2_sealed_artifact_tools", HERE / "run003_q_artifact_tools_v2r2.py")
    bindpath = load(
        "_v2r2_sealed_bind", HERE / "offline_run003_q_bindpath_regression_v2r2.py"
    ).whole_driver_mock_progression(artifact_tools)
    shell_ledger = load(
        "_v2r2_sealed_shell", HERE / "offline_run003_q_shell_ledger_regression_v2r2.py"
    ).sealed_regression()
    final_path = HERE / "run003_q_launch_once_v2r2.final.py"
    final_payload = text_source(final_path)
    compile(final_payload, str(final_path), "exec")
    final_launcher = load("_v2r2_final_launcher", final_path)
    original_popen = final_launcher.subprocess.Popen

    def forbidden_popen(*_args: object, **_kwargs: object) -> None:
        fail("launcher Audit attempted to start a process")

    final_launcher.subprocess.Popen = forbidden_popen
    try:
        audited_driver, _identities, _argv = final_launcher.audit()
    finally:
        final_launcher.subprocess.Popen = original_popen
    if sha256(audited_driver) != driver["driver"]["sha256"]:
        fail("final launcher and driver materializer disagree")
    for output in OUTPUTS:
        path = HERE / output
        if path.exists() or path.is_symlink():
            fail(f"launcher Audit created a local output: {path}")
    return {
        "bindpath": bindpath,
        "driver": driver,
        "launcher": launcher,
        "network_used": False,
        "package": package,
        "shell_ledger": shell_ledger,
        "status": "offline-v2r2-sealed-audit-passed",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("Source", "Sealed"), default="Sealed")
    args = parser.parse_args()
    frozen_before = frozen_v2r1_snapshot()
    repository_before = repository_snapshot()
    result: dict[str, object] = {
        "frozen_v2r1": frozen_before,
        "network_used": False,
        "phase": args.phase,
        "repository": repository_before,
        "source": source_audit(),
        "status": "offline-v2r2-source-audit-passed",
    }
    if args.phase == "Sealed":
        result["sealed"] = sealed_audit()
        result["status"] = "offline-v2r2-sealed-transport-audit-passed"
    if repository_snapshot() != repository_before:
        fail("sealed repository changed during offline audit")
    if frozen_v2r1_snapshot() != frozen_before:
        fail("preserved v2r1 changed during offline audit")
    print(canonical(result).decode("ascii"), end="")


if __name__ == "__main__":
    try:
        main()
    except AuditError as exc:
        raise SystemExit(f"RUN003_Q_V2R2_CORE_AUDIT_ERROR: {exc}") from exc
