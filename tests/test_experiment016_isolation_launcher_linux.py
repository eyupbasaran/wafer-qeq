from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments/016_generic_csl_backend"
SOURCE = EXPERIMENT / "isolation_launcher_linux.c"
MANIFEST = EXPERIMENT / "isolation_launcher_linux.build.json"

EXPECTED_GATES = {
    "EXP016_COMPILE_OPERATION_READY",
    "EXP016_FD_PINNED_EXECUTION_READY",
    "EXP016_INERT_PROBE_OPERATION_READY",
    "EXP016_NATIVE_LAUNCHER_READY",
    "EXP016_PRIVILEGED_HOST_QUALIFIED",
}
EXPECTED_BUILD_ARGV = [
    "{cc}",
    "-std=c17",
    "-O2",
    "-Wall",
    "-Wextra",
    "-Werror",
    "-Wpedantic",
    "-fno-common",
    "-fno-ident",
    "-ffile-prefix-map={repo_root}=.",
    "-Wl,--build-id=none",
    "{source}",
    "-o",
    "{output}",
]
EXPECTED_BUILD_ENVIRONMENT = {
    "LANG": "C",
    "LC_ALL": "C",
    "PATH": "/usr/bin:/bin",
    "SOURCE_DATE_EPOCH": "0",
    "TMPDIR": "{tmpdir}",
    "TZ": "UTC",
}


def _reject_duplicate_keys(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _manifest() -> dict[str, object]:
    return json.loads(
        MANIFEST.read_text(encoding="utf-8"),
        object_pairs_hook=_reject_duplicate_keys,
    )


def _source_constants(text: str) -> dict[str, int]:
    pairs = re.findall(
        r"^\s+(EXP016_[A-Z0-9_]+)\s*=\s*([0-9]+),?$",
        text,
        flags=re.MULTILINE,
    )
    constants = {name: int(value) for name, value in pairs}
    assert len(constants) == len(pairs)
    return constants


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_launcher_manifest_is_canonical_and_binds_exact_source() -> None:
    raw = MANIFEST.read_text(encoding="utf-8")
    manifest = _manifest()
    canonical = json.dumps(
        manifest,
        sort_keys=True,
        indent=2,
        ensure_ascii=True,
        allow_nan=False,
    )
    assert raw == f"{canonical}\n"

    source = manifest["source"]
    assert isinstance(source, dict)
    assert source == {
        "bytes": SOURCE.stat().st_size,
        "path": SOURCE.name,
        "sha256": _sha256(SOURCE),
    }
    assert manifest["schema"] == "waferqeq.exp016.native-launcher-build.v1"
    assert manifest["state"] == "development-disabled"
    assert manifest["protocol_version"] == 2


def test_every_native_launcher_operation_gate_is_literal_zero() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    constants = _source_constants(text)
    actual_gates = {
        name
        for name in constants
        if name.endswith("_READY") or name == "EXP016_PRIVILEGED_HOST_QUALIFIED"
    }
    assert actual_gates == EXPECTED_GATES
    assert {constants[name] for name in actual_gates} == {0}
    for gate in EXPECTED_GATES:
        assert re.search(
            rf"_Static_assert\(\s*{re.escape(gate)}\s*==\s*0,",
            text,
        )


def test_launcher_protocol_v2_binds_exact_fd_roles() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    constants = _source_constants(text)
    assert {
        name: constants[name]
        for name in (
            "EXP016_LAUNCHER_ABI_VERSION",
            "EXP016_PROTOCOL_VERSION",
            "EXP016_EXIT_DISABLED",
            "EXP016_FD_CANONICAL_REQUEST",
            "EXP016_FD_CONTROL_SOCK_SEQPACKET",
            "EXP016_FD_SEALED_SOURCE_ROOT",
            "EXP016_FD_FRESH_CAMPAIGN_ROOT",
            "EXP016_FD_APPTAINER_EXECUTABLE",
            "EXP016_FD_SDK_SIF",
            "EXP016_FD_EXECUTABLE_CLOSURE_MANIFEST",
            "EXP016_EXPECTED_FD_COUNT",
        )
    } == {
        "EXP016_LAUNCHER_ABI_VERSION": 2,
        "EXP016_PROTOCOL_VERSION": 2,
        "EXP016_EXIT_DISABLED": 78,
        "EXP016_FD_CANONICAL_REQUEST": 3,
        "EXP016_FD_CONTROL_SOCK_SEQPACKET": 4,
        "EXP016_FD_SEALED_SOURCE_ROOT": 5,
        "EXP016_FD_FRESH_CAMPAIGN_ROOT": 6,
        "EXP016_FD_APPTAINER_EXECUTABLE": 7,
        "EXP016_FD_SDK_SIF": 8,
        "EXP016_FD_EXECUTABLE_CLOSURE_MANIFEST": 9,
        "EXP016_EXPECTED_FD_COUNT": 7,
    }
    assert "Experiment016 isolation launcher requires C17" in text
    for name in (
        "EXP016_PROTOCOL_VERSION",
        "EXP016_FD_CANONICAL_REQUEST",
        "EXP016_FD_CONTROL_SOCK_SEQPACKET",
        "EXP016_FD_SEALED_SOURCE_ROOT",
        "EXP016_FD_FRESH_CAMPAIGN_ROOT",
        "EXP016_FD_APPTAINER_EXECUTABLE",
        "EXP016_FD_SDK_SIF",
        "EXP016_FD_EXECUTABLE_CLOSURE_MANIFEST",
    ):
        assert f"{name} == {constants[name]}" in text


def test_disabled_main_has_no_input_or_side_effect_surface() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    assert re.search(
        r"int\s+main\(void\)\s*\{\s*"
        r"(?:/\*.*?\*/\s*)?return EXP016_EXIT_DISABLED;\s*\}\s*\Z",
        text,
        flags=re.DOTALL,
    )
    assert "#include" not in text
    forbidden_calls = (
        "clone",
        "connect",
        "execve",
        "execveat",
        "fork",
        "fprintf",
        "getenv",
        "mount",
        "open",
        "openat",
        "openat2",
        "popen",
        "posix_spawn",
        "printf",
        "prctl",
        "puts",
        "read",
        "setenv",
        "setns",
        "setrlimit",
        "socket",
        "system",
        "unshare",
        "vfork",
        "write",
    )
    for function in forbidden_calls:
        assert re.search(rf"\b{function}\s*\(", text) is None
    assert "syscall" not in text
    assert "__asm" not in text


def test_build_recipe_is_direct_argv_and_non_promotable() -> None:
    manifest = _manifest()
    build = manifest["build"]
    compiler = manifest["compiler"]
    operations = manifest["operations"]
    qualification = manifest["qualification"]
    assert isinstance(build, dict)
    assert isinstance(compiler, dict)
    assert isinstance(operations, dict)
    assert isinstance(qualification, dict)

    assert build == {
        "argv": EXPECTED_BUILD_ARGV,
        "environment": EXPECTED_BUILD_ENVIRONMENT,
        "shell": False,
    }
    assert compiler == {
        "binary_sha256": None,
        "driver": "cc",
        "identity_frozen": False,
        "version": None,
    }
    assert operations
    assert set(operations.values()) == {False}
    assert qualification == {
        "binary_reproducibility_claim": False,
        "linux_runtime_qualified": False,
        "privileged_host_qualified": False,
        "release_eligible": False,
    }
    assert manifest["forbidden_invocations"] == [
        "apptainer",
        "cs_python",
        "cslc",
        "fabric_simulator",
        "wse",
    ]
    assert manifest["output_retention"] == "delete-after-test-never-publish"
    assert manifest["target"] == {
        "architecture": None,
        "libc": None,
        "os": "linux",
    }


@pytest.mark.skipif(
    sys.platform != "linux",
    reason="the native launcher is deliberately Linux-only",
)
def test_linux_system_cc_builds_and_disabled_binary_is_inert(
    tmp_path: Path,
) -> None:
    cc = Path("/usr/bin/cc")
    assert cc.is_file(), "the G1-S source-gate host must provide /usr/bin/cc"
    cc = cc.resolve(strict=True)
    source = SOURCE.resolve(strict=True)
    output = tmp_path / "isolation_launcher_linux"
    compiler_tmp = tmp_path / "compiler-tmp"
    compiler_tmp.mkdir()

    substitutions = {
        "{cc}": str(cc),
        "{output}": str(output),
        "{source}": str(source),
    }
    argv: list[str] = []
    for argument in EXPECTED_BUILD_ARGV:
        if argument == "-ffile-prefix-map={repo_root}=.":
            argv.append(f"-ffile-prefix-map={REPO.resolve()}=.")
        else:
            argv.append(substitutions.get(argument, argument))
    environment = {
        key: (str(compiler_tmp) if value == "{tmpdir}" else value)
        for key, value in EXPECTED_BUILD_ENVIRONMENT.items()
    }
    built = subprocess.run(
        argv,
        cwd=REPO,
        env=environment,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=30,
    )
    assert built.returncode == 0, built.stderr.decode("utf-8", errors="replace")
    assert output.is_file()

    before_names = sorted(path.name for path in tmp_path.iterdir())
    before_hash = _sha256(output)
    executed = subprocess.run(
        [str(output)],
        cwd=tmp_path,
        env={"LANG": "C", "LC_ALL": "C", "TZ": "UTC"},
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        close_fds=True,
        timeout=2,
    )
    assert executed.returncode == 78
    assert executed.stdout == b""
    assert executed.stderr == b""
    assert sorted(path.name for path in tmp_path.iterdir()) == before_names
    assert _sha256(output) == before_hash
