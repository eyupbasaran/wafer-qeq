#!/usr/bin/env python3
"""Offline exact-delta regression for the Run003 v2r2 container probe."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import stat


HERE = Path(__file__).resolve().parent
FROZEN = HERE.parent / "run003-q-ee74a8e9-offline-v2r1" / "run003_q_container_probe_v2.py"
CANDIDATE = HERE / "run003_q_container_probe_v2r2.py"
REMOVALS = (
    b'        "USER": "ubuntu",\n',
    b'        "LOGNAME": "ubuntu",\n',
)
EXPECTED_ENVIRONMENT = {
    "HOME": "/home/ubuntu",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONNOUSERSITE": "1",
    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
}
REQUIRED_SECURITY_FRAGMENTS = (
    b'if args.governance_commit != GOVERNANCE_COMMIT:',
    b'if Path.cwd().resolve() != args.repo_root.resolve():',
    b'if os.environ.get(name) != expected:',
    b'assert_regular(path, label=role)',
    b'if args.sdk_directory.is_symlink() or not args.sdk_directory.is_dir():',
    b'assert_regular(args.sdk_artifact, label="frozen SDK artifact")',
    b'if args.sdk_artifact.parent != args.sdk_directory:',
    b'entry = exact_mount(entries, path)',
    b'if "ro" not in entry["mount_options"] or "rw" in entry["mount_options"]:',
    b'if "rw" not in repo_mount["mount_options"] or "ro" in repo_mount["mount_options"]:',
    b'denial = denied_write(path, expected_errno)',
    b'sdk_denial = denied_write(args.sdk_artifact, 30, append_without_write=True)',
    b'home = exact_mount(entries, Path("/home/ubuntu"))',
    b'"filesystem_type": "tmpfs"',
    b'"mount_source": "tmpfs"',
    b're.fullmatch(r"master:[1-9][0-9]*", optional[0]) is None',
    b'if args.unbound_control.exists() or args.unbound_control.is_symlink():',
    b'"compiler_executed": False',
    b'"materialization_executed": False',
    b'"simulator_or_runtime_executed": False',
    b'"timing_or_outcome_accessed": False',
    b'"physical_wse3_executed": False',
    b'"compiled_tree_audit_executed": False',
    b'"fabric_simulator_executed": False',
    b'"timer_free_qualification_executed": False',
    b'"retained_timing_executed": False',
    b'"chemistry_outcome_observed": False',
    b'"performance_outcome_observed": False',
    b'write_new(args.qualified_output, qualified_payload)',
    b'write_new(args.output_record, payload)',
)


class RegressionError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise RegressionError(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable(path: Path, *, label: str) -> bytes:
    before = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"{label} is not a single-link regular non-symlink")
    payload = path.read_bytes()
    after = path.lstat()
    fields = (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"
    )
    if tuple(getattr(before, name) for name in fields) != tuple(
        getattr(after, name) for name in fields
    ) or len(payload) != before.st_size:
        fail(f"{label} changed while read")
    if b"\r" in payload or not payload.endswith(b"\n"):
        fail(f"{label} is not LF-only and LF-terminated")
    return payload


def expected_candidate(frozen: bytes) -> bytes:
    expected = frozen
    for removal in REMOVALS:
        if frozen.count(removal) != 1:
            fail(f"frozen removal cardinality differs: {removal!r}")
        expected = expected.replace(removal, b"", 1)
    return expected


def environment_literal(tree: ast.AST) -> dict[str, str]:
    assignments = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "expected_environment" for target in node.targets)
    ]
    if len(assignments) != 1 or not isinstance(assignments[0].value, ast.Dict):
        fail("expected_environment assignment topology differs")
    result: dict[str, str] = {}
    for key, value in zip(assignments[0].value.keys, assignments[0].value.values, strict=True):
        if (
            not isinstance(key, ast.Constant)
            or type(key.value) is not str
            or not isinstance(value, ast.Constant)
            or type(value.value) is not str
            or key.value in result
        ):
            fail("expected_environment is not an exact string dictionary")
        result[key.value] = value.value
    return result


def validate(payload: bytes, expected: bytes) -> None:
    if payload != expected:
        fail("container probe differs beyond exact USER/LOGNAME line deletion")
    try:
        tree = ast.parse(payload, filename=str(CANDIDATE))
    except SyntaxError as exc:
        raise RegressionError("candidate container probe does not compile") from exc
    if environment_literal(tree) != EXPECTED_ENVIRONMENT:
        fail("candidate in-container environment contract differs")
    if b'"USER":' in payload or b'"LOGNAME":' in payload:
        fail("candidate still requires USER or LOGNAME in-container")
    for fragment in REQUIRED_SECURITY_FRAGMENTS:
        expected_count = expected.count(fragment)
        if expected_count < 1 or payload.count(fragment) != expected_count:
            fail(f"retained security/environment fragment cardinality differs: {fragment!r}")


def expect_rejection(payload: bytes, expected: bytes, *, label: str) -> None:
    try:
        validate(payload, expected)
    except RegressionError:
        return
    fail(f"negative mutation was accepted: {label}")


def regression() -> dict[str, object]:
    frozen = stable(FROZEN, label="frozen v2r1 container probe")
    candidate = stable(CANDIDATE, label="candidate v2r2 container probe")
    expected = expected_candidate(frozen)
    validate(candidate, expected)
    negative_labels: list[str] = []
    for index, fragment in enumerate(REQUIRED_SECURITY_FRAGMENTS):
        mutated = candidate.replace(fragment, b"", 1)
        if mutated == candidate:
            fail(f"negative mutation did not apply: retained-{index}")
        label = f"remove-retained-check-{index}"
        expect_rejection(mutated, expected, label=label)
        negative_labels.append(label)
    insertion = b'        "HOME": "/home/ubuntu",\n'
    for name in (b"USER", b"LOGNAME"):
        mutated = candidate.replace(
            insertion,
            insertion + b'        "' + name + b'": "ubuntu",\n',
            1,
        )
        label = f"reintroduce-{name.decode('ascii').lower()}"
        expect_rejection(mutated, expected, label=label)
        negative_labels.append(label)
    for original, replacement, label in (
        (b'"HOME": "/home/ubuntu"', b'"HOME": "/tmp"', "change-home"),
        (b'"PYTHONDONTWRITEBYTECODE": "1"', b'"PYTHONDONTWRITEBYTECODE": "0"', "change-bytecode"),
        (b'"PYTHONNOUSERSITE": "1"', b'"PYTHONNOUSERSITE": "0"', "change-usersite"),
        (
            b'"PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"',
            b'"PYTEST_DISABLE_PLUGIN_AUTOLOAD": "0"',
            "change-pytest-autoload",
        ),
    ):
        mutated = candidate.replace(original, replacement, 1)
        expect_rejection(mutated, expected, label=label)
        negative_labels.append(label)
    return {
        "candidate": {"bytes": len(candidate), "sha256": sha256(candidate)},
        "frozen_v2r1": {"bytes": len(frozen), "sha256": sha256(frozen)},
        "negative_count": len(negative_labels),
        "negative_labels": negative_labels,
        "removed_environment_requirements": ["USER", "LOGNAME"],
        "retained_environment": EXPECTED_ENVIRONMENT,
        "retained_security_fragment_count": len(REQUIRED_SECURITY_FRAGMENTS),
        "status": "exact-two-line-container-environment-delta-passed",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.parse_args()
    print(json.dumps(regression(), sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except RegressionError as exc:
        raise SystemExit(f"RUN003_Q_V2R2_ENV_REGRESSION_ERROR: {exc}") from exc
