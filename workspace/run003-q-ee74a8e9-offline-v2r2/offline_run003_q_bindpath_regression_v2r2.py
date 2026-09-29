#!/usr/bin/env python3
"""Offline regression for the exact Run003 Q v2r2 bind-path dataflow."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tarfile
from typing import Any


HERE = Path(__file__).resolve().parent
QUALIFIER = HERE / "run003_q_qualify_v2r2.sh"
ARTIFACT_TOOLS = HERE / "run003_q_artifact_tools_v2r2.py"
DRIVER = HERE / "run003_q_one_connection_driver_v2r2.materialized.sh"
DRIVER_TEMPLATE = HERE / "run003_q_one_connection_driver_v2r2.template.sh"
PACKAGE = HERE / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r2.tar"
DRIVER_MATERIALIZER = HERE / "materialize_run003_q_driver_v2r2.py"
GIT_BASH = Path(r"C:\Program Files\Git\usr\bin\bash.exe")
GIT_BASH_BYTES = 2_553_064
GIT_BASH_SHA256 = "fc362aae1f217d34d02237d99527839dd6cf85b37c7a0277109400bfa0faa594"
NAMESPACE = "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3"
QUALIFIER_MEMBER = "payload/scripts/run003_q_qualify_v2r2.sh"
TOOLS_MEMBER = "payload/scripts/run003_q_artifact_tools_v2r2.py"
EXPECTED_BINDPATH = (
    "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3/"
    "wafer-qeq-m4-run-001-compile-failure-478a8079.tar:"
    "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3/"
    "wafer-qeq-m4-run-001-compile-failure-478a8079.tar:ro,"
    "/home/ubuntu/.waferqeq-m4-v2-run-001.claim:"
    "/home/ubuntu/.waferqeq-m4-v2-run-001.claim:ro,"
    "/home/ubuntu/.waferqeq-m4-v2-run-002.claim:"
    "/home/ubuntu/.waferqeq-m4-v2-run-002.claim:ro,"
    "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3/"
    "m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json:"
    "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3/"
    "m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json:ro,"
    "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3/"
    "verify_m4_run002_g16_science_attempt004_failure_closure_v1.py:"
    "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3/"
    "verify_m4_run002_g16_science_attempt004_failure_closure_v1.py:ro,"
    "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3/"
    "m4-run002-g16-science-attempt004-evidence-v2.tar.gz:"
    "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3/"
    "m4-run002-g16-science-attempt004-evidence-v2.tar.gz:ro,"
    "/home/ubuntu/software/cerebras/sdk/cs_sdk:"
    "/home/ubuntu/software/cerebras/sdk/cs_sdk:ro"
)
EXPECTED_BINDPATH_SHA256 = "bf1f57f483e02ba4f12e945ea27bc2cfc532f5cb1fdfce67ae50a2b5ae253c32"


class RegressionError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise RegressionError(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def stable(path: Path, *, label: str, expected_nlink: int = 1) -> bytes:
    before = path.lstat()
    if (
        path.is_symlink()
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != expected_nlink
    ):
        fail(f"{label} regular-file/link identity differs: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    fields = (
        "st_dev",
        "st_ino",
        "st_mode",
        "st_nlink",
        "st_size",
        "st_mtime_ns",
        "st_ctime_ns",
    )
    if tuple(getattr(before, field) for field in fields) != tuple(
        getattr(after, field) for field in fields
    ) or len(payload) != before.st_size:
        fail(f"{label} changed while read: {path}")
    return payload


def load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        fail(f"cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def exact_line(text: str, prefix: str) -> str:
    matches = [line for line in text.splitlines() if line.startswith(prefix)]
    if len(matches) != 1:
        fail(f"qualifier assignment cardinality differs: {prefix}")
    return matches[0]


def expected_bindpath() -> str:
    paths = (
        f"{NAMESPACE}/wafer-qeq-m4-run-001-compile-failure-478a8079.tar",
        "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
        "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
        f"{NAMESPACE}/m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json",
        f"{NAMESPACE}/verify_m4_run002_g16_science_attempt004_failure_closure_v1.py",
        f"{NAMESPACE}/m4-run002-g16-science-attempt004-evidence-v2.tar.gz",
        "/home/ubuntu/software/cerebras/sdk/cs_sdk",
    )
    constructed = ",".join(f"{path}:{path}:ro" for path in paths)
    if constructed != EXPECTED_BINDPATH:
        fail("independent exact bind-path literal and constructed paths disagree")
    if sha256(EXPECTED_BINDPATH.encode("ascii")) != EXPECTED_BINDPATH_SHA256:
        fail("independent exact bind-path SHA-256 differs")
    return EXPECTED_BINDPATH


def shell_expanded_bindpath(qualifier_payload: bytes) -> str:
    bash = stable(GIT_BASH, label="pinned direct Git Bash")
    if len(bash) != GIT_BASH_BYTES or sha256(bash) != GIT_BASH_SHA256:
        fail("direct Git Bash identity differs")
    if b"\r" in qualifier_payload or not qualifier_payload.endswith(b"\n"):
        fail("qualifier newline contract differs")
    try:
        text = qualifier_payload.decode("ascii")
    except UnicodeDecodeError as exc:
        raise RegressionError("qualifier is not ASCII") from exc

    literal_prefixes = (
        "readonly SDK_DIRECTORY=",
        "readonly RUN001_CLAIM=",
        "readonly RUN002_CLAIM=",
        "readonly QUALIFICATION_NAMESPACE=",
        "readonly RUN001_ARCHIVE_NAME=",
        "readonly ATTEMPT004_CLOSURE_NAME=",
        "readonly ATTEMPT004_VERIFIER_NAME=",
        "readonly ATTEMPT004_ARCHIVE_NAME=",
    )
    derived_prefixes = (
        "readonly RUN001_ARCHIVE=",
        "readonly ATTEMPT004_CLOSURE=",
        "readonly ATTEMPT004_VERIFIER=",
        "readonly ATTEMPT004_ARCHIVE=",
        "readonly CS_PYTHON_BINDPATH=",
    )
    literal_lines = [exact_line(text, prefix) for prefix in literal_prefixes]
    derived_lines = [exact_line(text, prefix) for prefix in derived_prefixes]
    if any(
        not re.fullmatch(r"readonly [A-Z0-9_]+=(?:'[^']*'|\"[^\"]*\")", line)
        for line in [*literal_lines, *derived_lines]
    ):
        fail("selected qualifier assignment escaped the inert shell grammar")
    script = "\n".join(
        [
            "set -euo pipefail",
            *literal_lines,
            'NAMESPACE="${QUALIFICATION_NAMESPACE}"',
            "readonly NAMESPACE",
            *derived_lines,
            "printf '%s\\n' \"${CS_PYTHON_BINDPATH}\"",
            "",
        ]
    )
    environment = {
        "HOME": str(HERE / "nonexistent-home"),
        "PATH": r"C:\Windows\System32;C:\Program Files\Git\bin;C:\Program Files\Git\usr\bin",
        "LC_ALL": "C",
        "LANG": "C",
        "TZ": "UTC",
    }
    try:
        result = subprocess.run(
            [str(GIT_BASH), "--noprofile", "--norc", "-c", script],
            cwd=HERE,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            shell=False,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RegressionError("offline shell expansion failed to run") from exc
    if result.returncode != 0 or result.stderr:
        fail(
            "offline shell expansion failed: "
            + result.stderr.decode("utf-8", errors="replace")[:500]
        )
    expected = expected_bindpath().encode("ascii") + b"\n"
    if result.stdout != expected:
        fail("actual qualifier shell-expanded bind path differs")
    actual = result.stdout[:-1].decode("ascii")
    if "\\" in actual:
        fail("actual qualifier bind path contains a platform separator")
    return actual


def ledger_regression(qualifier_payload: bytes, tools: Any) -> dict[str, object]:
    actual = shell_expanded_bindpath(qualifier_payload)
    ledger = tools.bindpath_ledger(actual)
    entries = actual.split(",")
    if (
        len(entries) != 7
        or ledger.get("entry_count") != 7
        or ledger.get("status") != "explicit-apptainer-bindpath-verified"
    ):
        fail("positive seven-entry bind-path ledger result differs")
    rejected: list[int] = []
    for index in range(7):
        mutated = list(entries)
        if not mutated[index].endswith(":ro"):
            fail(f"bind-path entry {index} lacks the frozen read-only mode")
        mutated[index] = mutated[index][:-3] + ":rw"
        try:
            tools.bindpath_ledger(",".join(mutated))
        except tools.ArtifactError:
            rejected.append(index)
        else:
            fail(f"per-entry bind-path mutation was accepted: {index}")

    old_buggy = list(entries)
    for index in (0, 3, 4, 5):
        basename = old_buggy[index].split(":", 1)[0].rsplit("/", 1)[1]
        old_path = f"/home/ubuntu/{basename}"
        old_buggy[index] = f"{old_path}:{old_path}:ro"
    reordered = list(entries)
    reordered[0], reordered[1] = reordered[1], reordered[0]
    source, destination, mode = entries[0].split(":")
    negative_cases = {
        "duplicate": ",".join([*entries[:-1], entries[0]]),
        "extra-host-home-root": actual + ",/home/ubuntu:/home/ubuntu:ro",
        "missing": ",".join(entries[:-1]),
        "namespace-v2": actual.replace("ee74a8e959cc-v3", "ee74a8e959cc-v2"),
        "non-ro": actual.replace(":ro", ":rw", 1),
        "old-buggy-host-evidence-paths": ",".join(old_buggy),
        "reordered": ",".join(reordered),
        "source-destination-mismatch": ",".join(
            [f"{source}:/home/ubuntu/mismatched-destination:{mode}", *entries[1:]]
        ),
    }
    negative_rejections: list[str] = []
    for label, candidate in negative_cases.items():
        if candidate == actual:
            fail(f"bind-path negative mutation was ineffective: {label}")
        try:
            tools.bindpath_ledger(candidate)
        except tools.ArtifactError:
            negative_rejections.append(label)
        else:
            fail(f"bind-path negative mutation was accepted: {label}")
    return {
        "bindpath_bytes": len(actual.encode("ascii")),
        "bindpath_sha256": sha256(actual.encode("ascii")),
        "entry_count": 7,
        "ledger": ledger,
        "negative_classes_rejected": sorted(negative_rejections),
        "per_entry_mode_mutations_rejected": rejected,
        "shell_expansion": "exact-qualifier-assignment-evaluated-by-bash",
        "status": "exact-positive-parity-and-seven-independent-mutations-passed",
    }


def package_member(package_payload: bytes, name: str) -> bytes:
    try:
        archive = tarfile.open(fileobj=io.BytesIO(package_payload), mode="r:")
    except (OSError, tarfile.TarError) as exc:
        raise RegressionError("sealed qualification package is unreadable") from exc
    with archive:
        members = archive.getmembers()
        if len({member.name for member in members}) != len(members):
            fail("sealed package contains duplicate member names")
        matches = [member for member in members if member.name == name]
        if len(matches) != 1 or not matches[0].isreg():
            fail(f"sealed package member cardinality/type differs: {name}")
        stream = archive.extractfile(matches[0])
        if stream is None:
            fail(f"cannot read sealed package member: {name}")
        return stream.read()


def validate_prior_failure_fixture(fixture: dict[str, object]) -> None:
    expected_logs = {
        "container-probe.stdout": (0, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
        "container-probe.stderr": (830, "a6207b866a60ad6e9c47291f4adacb03848af365be4127a4dc90bcb33e218f3b"),
        "container-probe.exit-status": (2, "4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865"),
    }
    if type(fixture) is not dict or set(fixture) != {"logs", "outputs"}:
        fail("prior-failure fixture topology differs")
    logs = fixture.get("logs")
    outputs = fixture.get("outputs")
    if type(logs) is not dict or set(logs) != set(expected_logs):
        fail("prior-failure log inventory differs")
    for name, (expected_bytes, expected_sha256) in expected_logs.items():
        record = logs.get(name)
        if (
            type(record) is not dict
            or set(record)
            != {"bytes", "content", "mode", "nlink", "owner", "regular", "sha256", "symlink"}
            or record.get("regular") is not True
            or record.get("symlink") is not False
            or type(record.get("nlink")) is not int
            or record.get("nlink") != 1
            or record.get("mode") != "0600"
            or record.get("owner") != "ubuntu"
            or type(record.get("bytes")) is not int
            or record.get("bytes") != expected_bytes
            or record.get("sha256") != expected_sha256
        ):
            fail(f"prior-failure log identity differs: {name}")
        content = record.get("content")
        if name == "container-probe.stdout" and content != b"":
            fail("prior-failure stdout content differs")
        if name == "container-probe.exit-status" and content != b"1\n":
            fail("prior-failure exit-status content differs")
        if name == "container-probe.stderr" and content is not None:
            fail("prior-failure stderr model must rely on its exact content hash")
    if (
        type(outputs) is not dict
        or set(outputs) != {"container-mount.json", "qualified-output-probe.json"}
    ):
        fail("prior-failure expected-absent output inventory differs")
    for name, record in outputs.items():
        if (
            type(record) is not dict
            or set(record) != {"exists", "symlink"}
            or record.get("exists") is not False
            or record.get("symlink") is not False
        ):
            fail(f"prior-failure output is not absent/non-symlink: {name}")


def prior_failure_preservation_regression(driver_text: str) -> dict[str, object]:
    required_fragments = (
        'readonly PRIOR_V2_EVIDENCE="${PRIOR_V2_NAMESPACE}/repo/tmp/run003-q-ee74a8e959cc-v2"',
        'readonly PRIOR_V2_PROBE_STDOUT="${PRIOR_V2_LOGS}/container-probe.stdout"',
        'readonly PRIOR_V2_PROBE_STDERR="${PRIOR_V2_LOGS}/container-probe.stderr"',
        'readonly PRIOR_V2_PROBE_EXIT="${PRIOR_V2_LOGS}/container-probe.exit-status"',
        'readonly PRIOR_V2_MOUNT_RECORD="${PRIOR_V2_RECORDS}/container-mount.json"',
        'readonly PRIOR_V2_QUALIFIED_OUTPUT="${PRIOR_V2_RECORDS}/qualified-output-probe.json"',
        'verify_prior_v2_probe_file() {',
        '&& "$(stat -c \'%h\' -- "${path}")" == \'1\'',
        '&& "$(stat -c \'%a\' -- "${path}")" == \'600\'',
        '&& "$(stat -c \'%U\' -- "${path}")" == \'ubuntu\'',
        'verify_prior_v2_probe_file "${PRIOR_V2_PROBE_STDOUT}" \'0\'',
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        'verify_prior_v2_probe_file "${PRIOR_V2_PROBE_STDERR}" \'830\'',
        "a6207b866a60ad6e9c47291f4adacb03848af365be4127a4dc90bcb33e218f3b",
        'verify_prior_v2_probe_file "${PRIOR_V2_PROBE_EXIT}" \'2\'',
        "4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865",
        '[[ "$(<"${PRIOR_V2_PROBE_EXIT}")" == \'1\' ]]',
        'for prior_v2_probe_absent in "${PRIOR_V2_MOUNT_RECORD}" "${PRIOR_V2_QUALIFIED_OUTPUT}"; do',
        '[[ ! -e "${prior_v2_probe_absent}" && ! -L "${prior_v2_probe_absent}" ]]',
    )
    first_write = driver_text.index("# This mkdir is deliberately the first remote filesystem write.")
    for fragment in required_fragments:
        if driver_text.count(fragment) != 1:
            fail(f"prior-failure driver fragment cardinality differs: {fragment}")
        if driver_text.index(fragment) >= first_write:
            fail(f"prior-failure check occurs after first v3 write: {fragment}")

    positive: dict[str, object] = {
        "logs": {
            "container-probe.stdout": {
                "bytes": 0, "content": b"", "mode": "0600", "nlink": 1,
                "owner": "ubuntu", "regular": True,
                "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
                "symlink": False,
            },
            "container-probe.stderr": {
                "bytes": 830, "content": None, "mode": "0600", "nlink": 1,
                "owner": "ubuntu", "regular": True,
                "sha256": "a6207b866a60ad6e9c47291f4adacb03848af365be4127a4dc90bcb33e218f3b",
                "symlink": False,
            },
            "container-probe.exit-status": {
                "bytes": 2, "content": b"1\n", "mode": "0600", "nlink": 1,
                "owner": "ubuntu", "regular": True,
                "sha256": "4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865",
                "symlink": False,
            },
        },
        "outputs": {
            "container-mount.json": {"exists": False, "symlink": False},
            "qualified-output-probe.json": {"exists": False, "symlink": False},
        },
    }
    validate_prior_failure_fixture(positive)
    import copy

    mutations: list[tuple[str, Any]] = [
        ("missing-log", lambda value: value["logs"].pop("container-probe.stdout")),
        ("symlink-log", lambda value: value["logs"]["container-probe.stderr"].__setitem__("symlink", True)),
        ("nonregular-log", lambda value: value["logs"]["container-probe.stderr"].__setitem__("regular", False)),
        ("nlink-log", lambda value: value["logs"]["container-probe.stderr"].__setitem__("nlink", 2)),
        ("mode-log", lambda value: value["logs"]["container-probe.stderr"].__setitem__("mode", "0400")),
        ("owner-log", lambda value: value["logs"]["container-probe.stderr"].__setitem__("owner", "root")),
        ("bytes-log", lambda value: value["logs"]["container-probe.stderr"].__setitem__("bytes", 829)),
        ("hash-log", lambda value: value["logs"]["container-probe.stderr"].__setitem__("sha256", "0" * 64)),
        ("content-exit", lambda value: value["logs"]["container-probe.exit-status"].__setitem__("content", b"0\n")),
        ("present-mount-record", lambda value: value["outputs"]["container-mount.json"].__setitem__("exists", True)),
        ("symlink-mount-record", lambda value: value["outputs"]["container-mount.json"].__setitem__("symlink", True)),
        ("present-qualified-output", lambda value: value["outputs"]["qualified-output-probe.json"].__setitem__("exists", True)),
        ("symlink-qualified-output", lambda value: value["outputs"]["qualified-output-probe.json"].__setitem__("symlink", True)),
    ]
    rejected: list[str] = []
    for label, mutate in mutations:
        candidate = copy.deepcopy(positive)
        mutate(candidate)
        try:
            validate_prior_failure_fixture(candidate)
        except RegressionError:
            rejected.append(label)
        else:
            fail(f"prior-failure negative mutation was accepted: {label}")
    return {
        "checks_before_first_v3_write": len(required_fragments),
        "negative_classes_rejected": rejected,
        "negative_count": len(rejected),
        "status": "exact-prior-v2r1-probe-failure-preservation-passed",
    }


def whole_driver_mock_progression(tools: Any) -> dict[str, object]:
    materializer = load("_v2_bindpath_driver_materializer", DRIVER_MATERIALIZER)
    driver = stable(DRIVER, label="materialized v2 driver")
    package = stable(PACKAGE, label="sealed v2 package")
    recovered = materializer.recover(driver)
    if recovered != package:
        fail("whole-driver recovered package differs from sealed package")

    qualifier_payload = package_member(package, QUALIFIER_MEMBER)
    tools_payload = package_member(package, TOOLS_MEMBER)
    if qualifier_payload != stable(QUALIFIER, label="local v2 qualifier"):
        fail("whole-driver packaged qualifier differs from local frozen source")
    if tools_payload != stable(ARTIFACT_TOOLS, label="local v2 artifact tools"):
        fail("whole-driver packaged artifact tools differ from local frozen source")

    try:
        driver_text = driver.decode("ascii")
    except UnicodeDecodeError as exc:
        raise RegressionError("materialized driver is not ASCII") from exc
    required_fragments = (
        f"readonly NAMESPACE='{NAMESPACE}'",
        '[[ ! -e "${NAMESPACE}" && ! -L "${NAMESPACE}" ]]',
        'mkdir -m 0700 -- "${NAMESPACE}"',
        'base64 -d >"${PACKAGE}"',
        'tar --extract --file "${PACKAGE}" --directory "${NAMESPACE}"',
        f'readonly QUALIFIER="${{NAMESPACE}}/{QUALIFIER_MEMBER}"',
        "exec /usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu",
    )
    positions: list[int] = []
    for fragment in required_fragments:
        if driver_text.count(fragment) != 1:
            fail(f"whole-driver progression fragment cardinality differs: {fragment}")
        positions.append(driver_text.index(fragment))
    if positions != sorted(positions) or len(set(positions)) != len(positions):
        fail("whole-driver local/mock progression order differs")

    regression = ledger_regression(qualifier_payload, tools)
    prior_failure = prior_failure_preservation_regression(driver_text)
    return {
        "driver": {"bytes": len(driver), "sha256": sha256(driver)},
        "embedded_package": {"bytes": len(recovered), "sha256": sha256(recovered)},
        "package": {"bytes": len(package), "sha256": sha256(package)},
        "progression_fragments_in_order": len(positions),
        "prior_failure_preservation": prior_failure,
        "qualifier": {"bytes": len(qualifier_payload), "sha256": sha256(qualifier_payload)},
        "regression": regression,
        "status": "whole-driver-local-mock-progression-through-ledger-passed",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("Source", "Sealed"), default="Source")
    args = parser.parse_args()
    tools = load("_v2_bindpath_artifact_tools", ARTIFACT_TOOLS)
    source_payload = stable(QUALIFIER, label="v2 qualifier source")
    result: dict[str, object] = {
        "network_used": False,
        "phase": args.phase,
        "source_regression": ledger_regression(source_payload, tools),
        "prior_failure_preservation": prior_failure_preservation_regression(
            stable(DRIVER_TEMPLATE, label="v2r2 driver template").decode("ascii")
        ),
        "status": "offline-bindpath-source-regression-passed",
    }
    if args.phase == "Sealed":
        result["whole_driver_mock_progression"] = whole_driver_mock_progression(tools)
        result["status"] = "offline-bindpath-sealed-regression-passed"
    print(canonical(result).decode("ascii"), end="")


if __name__ == "__main__":
    try:
        main()
    except RegressionError as exc:
        raise SystemExit(f"RUN003_Q_BINDPATH_REGRESSION_ERROR: {exc}") from exc
