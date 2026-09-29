"""Fail-closed Linux CI contracts for WaferQEq external artifacts.

This helper never acquires an artifact.  It validates JUnit outcomes, checks
that a source-only checkout is genuinely artifact-free, and runs adversarial
presence probes in disposable source copies.  The probes deliberately avoid
the caller's working tree so a developer's installed research artifacts are
never moved, overwritten, or deleted.
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import Iterable, Sequence
import xml.etree.ElementTree as ET


CHO105_RELATIVE_PATH = PurePosixPath("data/generated/lammps-reaxff-cho105-exact-v1")
GATE_E_RELATIVE_PATH = PurePosixPath(
    "evidence/gate-e/campaign-v4/"
    "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
)

CHO105_ABSENCE_REASON = "external content-addressed CHO105 artifact is not installed"
GATE_E_ABSENCE_REASON = "external content-addressed Gate E archive is not installed"

CHO105_MALFORMED_NODES = (
    "tests/test_experiment006_m3_geometry_batching.py::"
    "test_host_qualification_regenerates_frozen_scientific_semantics",
    "tests/test_experiment006_m3_geometry_batching.py::"
    "test_terminal_refresh_overwrites_reported_recursive_residual",
    "tests/test_experiment012_frontier_scheduler_a1.py::"
    "test_canonical_evidence_is_frozen_and_byte_replayable",
    "tests/test_experiment012_frontier_scheduler_a1.py::"
    "test_default_cli_replays_without_writing",
    "tests/test_experiment013_frontier_scheduler_a11.py::"
    "test_canonical_evidence_is_frozen_and_byte_replayable",
    "tests/test_experiment013_frontier_scheduler_a11.py::"
    "test_default_cli_replays_without_writing",
)
GATE_E_MALFORMED_NODES = ("tests/test_paper_evidence.py",)

CHO105_SCENARIOS = (
    "regular-file",
    "empty-directory",
    "wrong-three-file-layout",
    "broken-symlink",
)
GATE_E_SCENARIOS = (
    "directory-at-archive-path",
    "wrong-regular-file",
    "broken-symlink",
)

ISOLATION_UNIT_REQUIRED_PASSES = (
    "tests.test_experiment016_isolation_handoff_v2::"
    "test_all_launcher_supervisor_and_production_gates_remain_false",
    "tests.test_experiment016_isolation_handoff_v2::"
    "test_public_handoff_has_no_argv_env_path_endpoint_or_authority_input",
    "tests.test_experiment016_isolation_handoff_v2::"
    "test_v2_contract_is_canonical_exact_and_v1_booleans_are_not_runtime_proof",
    "tests.test_experiment016_isolation_handoff_v2::"
    "test_contract_rejects_noncanonical_duplicate_unknown_missing_and_type_confusion",
    "tests.test_experiment016_isolation_handoff_v2::"
    "test_fixed_fd_roles_and_single_sock_seqpacket_bundle_are_exact",
    "tests.test_experiment016_isolation_handoff_v2::"
    "test_toxic_host_environment_cannot_cross_the_handoff",
    "tests.test_experiment016_isolation_handoff_v2::"
    "test_ready_go_terminal_state_machine_accepts_one_exact_hash_chain",
    "tests.test_experiment016_isolation_handoff_v2::"
    "test_ready_go_terminal_state_machine_fails_closed_at_every_transition",
    "tests.test_experiment016_isolation_handoff_v2::"
    "test_frames_reject_authority_eligibility_compile_and_stream_type_confusion",
    "tests.test_experiment016_isolation_handoff_v2::"
    "test_every_result_and_contract_remains_noneligible_and_unqualified",
    "tests.test_experiment016_isolation_launcher_linux::"
    "test_launcher_manifest_is_canonical_and_binds_exact_source",
    "tests.test_experiment016_isolation_launcher_linux::"
    "test_every_native_launcher_operation_gate_is_literal_zero",
    "tests.test_experiment016_isolation_launcher_linux::"
    "test_launcher_protocol_v2_binds_exact_fd_roles",
    "tests.test_experiment016_isolation_launcher_linux::"
    "test_disabled_main_has_no_input_or_side_effect_surface",
    "tests.test_experiment016_isolation_launcher_linux::"
    "test_build_recipe_is_direct_argv_and_non_promotable",
    "tests.test_experiment016_isolation_launcher_linux::"
    "test_linux_system_cc_builds_and_disabled_binary_is_inert",
)

EXPERIMENT016_FULL_LINUX_EXPECTED_TESTS = 262
EXPERIMENT016_FULL_LINUX_PASS_NODE_IDS_SHA256 = (
    "566df09bea4a74dbbb3c1eeeb3078766b0d4df9aa4d293ae3bde24a6f2225537"
)
EXPERIMENT016_FULL_LINUX_EXPLICIT_DESELECTIONS = (
    "tests/test_experiment016_observation_supervisor.py::"
    "test_supervisor_is_explicitly_unrunnable_on_non_posix",
    "tests/test_experiment016_runtime_production.py::"
    "test_supervisor_is_explicitly_posix_only",
)

ISOLATION_UNIT_SOURCE_PATHS = (
    PurePosixPath(".github/workflows/python.yml"),
    PurePosixPath("experiments/016_generic_csl_backend/isolation_contract_v2.json"),
    PurePosixPath("experiments/016_generic_csl_backend/isolation_handoff_v2.py"),
    PurePosixPath(
        "experiments/016_generic_csl_backend/isolation_launcher_linux.build.json"
    ),
    PurePosixPath("experiments/016_generic_csl_backend/isolation_launcher_linux.c"),
    PurePosixPath("experiments/016_generic_csl_backend/observation_supervisor.py"),
    PurePosixPath("pyproject.toml"),
    PurePosixPath("requirements/linux-py311-build.txt"),
    PurePosixPath("requirements/linux-py311-dev-formal.txt"),
    PurePosixPath("tests/test_ci_artifact_contract.py"),
    PurePosixPath("tests/test_experiment016_isolation_handoff_v2.py"),
    PurePosixPath("tests/test_experiment016_isolation_launcher_linux.py"),
    PurePosixPath("tools/ci_artifact_contract.py"),
)

ISOLATION_UNIT_RECEIPT_SCHEMA = "waferqeq.exp016.isolation-unit-source-only-receipt.v1"
ISOLATION_UNIT_FALSE_GATES = (
    "authoritative_execution",
    "compiler_measurement",
    "external_timestamp",
    "independent_review",
    "production",
    "publication_evidence",
    "simulator_measurement",
    "timing_measurement",
    "wse_hardware_measurement",
)


class CIContractError(RuntimeError):
    """Raised when an explicit CI contract is not satisfied."""


@dataclass(frozen=True)
class JUnitReport:
    """Outcome counts and messages reconstructed from JUnit test cases."""

    tests: int
    passed: int
    failures: int
    errors: int
    skipped: int
    passed_names: tuple[str, ...]
    skip_messages: tuple[str, ...]


def _testcase_name(case: ET.Element) -> str:
    classname = case.attrib.get("classname", "")
    name = case.attrib.get("name", "<unnamed>")
    return f"{classname}::{name}" if classname else name


def parse_junit(path: Path) -> JUnitReport:
    """Parse a pytest JUnit document from its individual testcase elements."""

    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as error:
        raise CIContractError(f"cannot parse JUnit report {path}: {error}") from error

    cases = list(root.iter("testcase"))
    if not cases:
        raise CIContractError(f"JUnit report contains no test cases: {path}")

    passed_names: list[str] = []
    skip_messages: list[str] = []
    failures = 0
    errors = 0
    skipped = 0
    for case in cases:
        outcome_children = [
            child for child in case if child.tag in {"failure", "error", "skipped"}
        ]
        if len(outcome_children) > 1:
            raise CIContractError(
                f"JUnit testcase has multiple terminal outcomes: {_testcase_name(case)}"
            )
        if not outcome_children:
            passed_names.append(_testcase_name(case))
            continue

        outcome = outcome_children[0]
        if outcome.tag == "failure":
            failures += 1
        elif outcome.tag == "error":
            errors += 1
        else:
            skipped += 1
            skip_messages.append(outcome.attrib.get("message", ""))

    tests = len(cases)
    passed = tests - failures - errors - skipped
    if passed != len(passed_names):
        raise CIContractError("internally inconsistent JUnit outcome counts")
    return JUnitReport(
        tests=tests,
        passed=passed,
        failures=failures,
        errors=errors,
        skipped=skipped,
        passed_names=tuple(sorted(passed_names)),
        skip_messages=tuple(skip_messages),
    )


def _require_counts(
    report: JUnitReport,
    *,
    tests: int | None = None,
    passed: int | None = None,
    failures: int | None = None,
    errors: int | None = None,
    skipped: int | None = None,
) -> None:
    expected = {
        "tests": tests,
        "passed": passed,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
    }
    mismatches = {
        field: (wanted, getattr(report, field))
        for field, wanted in expected.items()
        if wanted is not None and getattr(report, field) != wanted
    }
    if mismatches:
        details = ", ".join(
            f"{field}: expected {wanted}, observed {observed}"
            for field, (wanted, observed) in mismatches.items()
        )
        raise CIContractError(f"JUnit contract mismatch: {details}")


def _pass_node_ids_sha256(nodes: tuple[str, ...]) -> str:
    """Hash one sorted, duplicate-free JUnit pass-node ledger."""

    ordered = tuple(sorted(nodes))
    if len(ordered) != len(set(ordered)):
        duplicates = sorted(
            node for node, count in Counter(ordered).items() if count != 1
        )
        raise CIContractError(
            "JUnit pass-node ledger contains duplicates: " + ", ".join(duplicates)
        )
    payload = ("\n".join(ordered) + "\n").encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def check_junit_contract(path: Path, contract: str) -> JUnitReport:
    """Validate one named JUnit contract and return the parsed report."""

    report = parse_junit(path)
    if contract == "source-full":
        if report.tests <= 0:
            raise CIContractError("source-full contract collected no tests")
        _require_counts(report, failures=0, errors=0)
    elif contract == "source-artifact-slice":
        _require_counts(
            report,
            tests=30,
            passed=8,
            failures=0,
            errors=0,
            skipped=22,
        )
        reason_counts = Counter()
        for message in report.skip_messages:
            if CHO105_ABSENCE_REASON in message:
                reason_counts["cho105"] += 1
            elif GATE_E_ABSENCE_REASON in message:
                reason_counts["gate-e"] += 1
            else:
                raise CIContractError(
                    f"unexpected artifact-required skip reason: {message!r}"
                )
        if reason_counts != {"cho105": 17, "gate-e": 5}:
            raise CIContractError(
                f"artifact-required skip distribution mismatch: {dict(reason_counts)}"
            )
    elif contract == "symlink":
        _require_counts(
            report,
            tests=4,
            passed=4,
            failures=0,
            errors=0,
            skipped=0,
        )
    elif contract == "artifact-slice":
        _require_counts(
            report,
            tests=30,
            passed=30,
            failures=0,
            errors=0,
            skipped=0,
        )
    elif contract == "artifact-full":
        if report.tests <= 0:
            raise CIContractError("artifact-full contract collected no tests")
        _require_counts(report, failures=0, errors=0, skipped=0)
    elif contract == "experiment016-linux":
        if report.tests <= 0:
            raise CIContractError("experiment016-linux contract collected no tests")
        _require_counts(report, failures=0, errors=0, skipped=0)
    elif contract == "experiment016-full-linux":
        _require_counts(
            report,
            tests=EXPERIMENT016_FULL_LINUX_EXPECTED_TESTS,
            passed=EXPERIMENT016_FULL_LINUX_EXPECTED_TESTS,
            failures=0,
            errors=0,
            skipped=0,
        )
        observed_digest = _pass_node_ids_sha256(report.passed_names)
        if observed_digest != EXPERIMENT016_FULL_LINUX_PASS_NODE_IDS_SHA256:
            raise CIContractError(
                "experiment016-full-linux exact pass-node digest differs: "
                f"expected {EXPERIMENT016_FULL_LINUX_PASS_NODE_IDS_SHA256}, "
                f"observed {observed_digest}"
            )
    elif contract == "experiment016-isolation-unit":
        if report.tests <= 0:
            raise CIContractError(
                "experiment016-isolation-unit contract collected no tests"
            )
        _require_counts(report, failures=0, errors=0, skipped=0)
        duplicates = sorted(
            node for node, count in Counter(report.passed_names).items() if count != 1
        )
        if duplicates:
            raise CIContractError(
                "experiment016-isolation-unit duplicate pass nodes: "
                + ", ".join(duplicates)
            )
        missing = sorted(
            set(ISOLATION_UNIT_REQUIRED_PASSES).difference(report.passed_names)
        )
        if missing:
            raise CIContractError(
                "experiment016-isolation-unit required pass nodes are missing: "
                + ", ".join(missing)
            )
    elif contract == "malformed-cho105":
        _require_counts(
            report,
            tests=6,
            passed=0,
            failures=4,
            errors=2,
            skipped=0,
        )
    elif contract == "malformed-gate-e":
        _require_counts(
            report,
            tests=5,
            passed=1,
            failures=1,
            errors=3,
            skipped=0,
        )
        if len(report.passed_names) != 1 or not report.passed_names[0].endswith(
            "::test_claim_matrix_does_not_promote_planned_claims"
        ):
            raise CIContractError(
                "the sole passing Gate E malformed-state test was not the "
                "source-resident claim-state test"
            )
    else:
        raise CIContractError(f"unknown JUnit contract: {contract}")
    return report


def _repository_path(root: Path, relative: PurePosixPath) -> Path:
    return root.joinpath(*relative.parts)


def _reject_symlink_components(root: Path, relative: PurePosixPath) -> None:
    current = root
    if current.is_symlink():
        raise CIContractError(f"repository root must not be a symlink: {root}")
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise CIContractError(
                f"artifact path contains a symlink component: {current}"
            )
        if not current.exists():
            break


def assert_artifacts_absent(root: Path) -> None:
    """Require both canonical external-artifact paths to be genuinely absent."""

    root = root.absolute()
    for relative in (CHO105_RELATIVE_PATH, GATE_E_RELATIVE_PATH):
        _reject_symlink_components(root, relative)
        candidate = _repository_path(root, relative)
        if candidate.exists() or candidate.is_symlink():
            raise CIContractError(
                f"source-only checkout contains external artifact path: {candidate}"
            )


def _validate_source_relative(raw: str) -> PurePosixPath:
    path = PurePosixPath(raw)
    if (
        not raw
        or "\\" in raw
        or path.is_absolute()
        or any(part in {"", ".", ".."} for part in path.parts)
        or path.as_posix() != raw
    ):
        raise CIContractError(f"noncanonical source inventory path: {raw!r}")
    return path


def _source_file_record(root: Path, relative: PurePosixPath) -> dict[str, object]:
    _reject_symlink_components(root, relative)
    source = _repository_path(root, relative)
    try:
        mode = source.lstat().st_mode
        payload = source.read_bytes()
    except OSError as error:
        raise CIContractError(
            f"cannot read isolation-unit source member {source}: {error}"
        ) from error
    if source.is_symlink() or not stat.S_ISREG(mode):
        raise CIContractError(
            f"isolation-unit receipt source member is not a regular file: {source}"
        )
    return {
        "path": relative.as_posix(),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _write_exclusive(path: Path, payload: bytes) -> None:
    if not path.parent.is_dir() or path.parent.is_symlink():
        raise CIContractError(
            f"receipt output parent must be a real directory: {path.parent}"
        )
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags, 0o600)
    except OSError as error:
        raise CIContractError(
            f"cannot create isolation-unit receipt {path}: {error}"
        ) from error
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as error:
        raise CIContractError(
            f"cannot write isolation-unit receipt {path}: {error}"
        ) from error
    finally:
        os.close(descriptor)


def build_isolation_unit_receipt(
    *,
    repository: Path,
    junit: Path,
    output: Path,
) -> dict[str, object]:
    """Write a deterministic, permanently non-authoritative source-only receipt."""

    repository = repository.resolve(strict=True)
    assert_artifacts_absent(repository)
    report = check_junit_contract(junit, "experiment016-isolation-unit")
    try:
        junit_payload = junit.read_bytes()
    except OSError as error:
        raise CIContractError(
            f"cannot read isolation-unit JUnit report {junit}: {error}"
        ) from error
    source_files = [
        _source_file_record(repository, relative)
        for relative in ISOLATION_UNIT_SOURCE_PATHS
    ]
    receipt: dict[str, object] = {
        "binary_payloads": {
            "included": False,
            "launcher_binary_identity_recorded": False,
        },
        "classification": "non-authoritative-source-only-unit-receipt",
        "eligibility_gates": {gate: False for gate in ISOLATION_UNIT_FALSE_GATES},
        "external_artifacts": {
            "canonical_paths_absent": True,
            "payload_bytes_included": False,
        },
        "junit": {
            "errors": report.errors,
            "failures": report.failures,
            "passed": report.passed,
            "passed_node_ids": list(report.passed_names),
            "required_pass_node_ids": list(ISOLATION_UNIT_REQUIRED_PASSES),
            "sha256": hashlib.sha256(junit_payload).hexdigest(),
            "size_bytes": len(junit_payload),
            "skipped": report.skipped,
            "tests": report.tests,
        },
        "receipt_schema": ISOLATION_UNIT_RECEIPT_SCHEMA,
        "receipt_version": 1,
        "source_files": source_files,
    }
    payload = (
        json.dumps(
            receipt,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
        + b"\n"
    )
    _write_exclusive(output, payload)
    return receipt


def _git_source_inventory(root: Path) -> tuple[PurePosixPath, ...]:
    command = (
        "git",
        "-c",
        f"safe.directory={root.resolve()}",
        "ls-files",
        "--cached",
        "--others",
        "--exclude-standard",
        "-z",
    )
    try:
        completed = subprocess.run(
            command,
            cwd=root,
            check=True,
            capture_output=True,
            timeout=30,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise CIContractError(
            f"cannot enumerate source-only inventory: {error}"
        ) from error

    try:
        records = completed.stdout.decode("utf-8").split("\0")
    except UnicodeDecodeError as error:
        raise CIContractError("Git source inventory is not UTF-8") from error
    paths = tuple(
        sorted(
            (_validate_source_relative(record) for record in records if record),
            key=lambda item: item.as_posix(),
        )
    )
    if not paths:
        raise CIContractError("Git source inventory is empty")

    for path in paths:
        if (
            path == CHO105_RELATIVE_PATH
            or CHO105_RELATIVE_PATH in path.parents
            or path == GATE_E_RELATIVE_PATH
        ):
            raise CIContractError(
                "external artifact is present in the source-only Git inventory: "
                f"{path.as_posix()}"
            )
    return paths


def _copy_source_snapshot(
    repository: Path,
    destination: Path,
    inventory: Iterable[PurePosixPath],
) -> None:
    destination.mkdir(parents=True, exist_ok=False)
    for relative in inventory:
        source = _repository_path(repository, relative)
        target = _repository_path(destination, relative)
        try:
            mode = source.lstat().st_mode
        except OSError as error:
            raise CIContractError(
                f"cannot stat source inventory member {source}: {error}"
            ) from error
        target.parent.mkdir(parents=True, exist_ok=True)
        if stat.S_ISREG(mode):
            shutil.copy2(source, target, follow_symlinks=False)
        elif stat.S_ISLNK(mode):
            try:
                os.symlink(os.readlink(source), target)
            except OSError as error:
                raise CIContractError(
                    f"cannot reproduce source symlink {source}: {error}"
                ) from error
        else:
            raise CIContractError(
                f"source inventory contains a special file: {relative.as_posix()}"
            )


def _make_malformed_artifact(root: Path, artifact: str, scenario: str) -> None:
    assert_artifacts_absent(root)
    if artifact == "cho105":
        candidate = _repository_path(root, CHO105_RELATIVE_PATH)
        allowed = CHO105_SCENARIOS
    elif artifact == "gate-e":
        candidate = _repository_path(root, GATE_E_RELATIVE_PATH)
        allowed = GATE_E_SCENARIOS
    else:
        raise CIContractError(f"unknown malformed artifact: {artifact}")
    if scenario not in allowed:
        raise CIContractError(f"unknown {artifact} malformed scenario: {scenario}")

    candidate.parent.mkdir(parents=True, exist_ok=True)
    if scenario in {"regular-file", "wrong-regular-file"}:
        candidate.write_bytes(b"deliberately wrong external artifact\n")
    elif scenario in {"empty-directory", "directory-at-archive-path"}:
        candidate.mkdir()
    elif scenario == "wrong-three-file-layout":
        candidate.mkdir()
        for name in ("arrays.npz", "manifest.json", "source-evidence.npz"):
            (candidate / name).write_bytes(
                f"deliberately wrong {name}\n".encode("ascii")
            )
    elif scenario == "broken-symlink":
        missing = root.parent / f"missing-{artifact}-artifact"
        if missing.exists() or missing.is_symlink():
            raise CIContractError(
                f"reserved broken-symlink target unexpectedly exists: {missing}"
            )
        try:
            os.symlink(missing, candidate, target_is_directory=artifact == "cho105")
        except OSError as error:
            raise CIContractError(
                f"Linux malformed-presence gate cannot create a symlink: {error}"
            ) from error


def _run_malformed_case(
    *,
    repository: Path,
    inventory: Sequence[PurePosixPath],
    work_root: Path,
    report_dir: Path,
    artifact: str,
    scenario: str,
    timeout_seconds: float,
) -> None:
    report_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=f"waferqeq-{artifact}-{scenario}-",
        dir=work_root,
    ) as temporary:
        source_copy = Path(temporary) / "source"
        _copy_source_snapshot(repository, source_copy, inventory)
        assert_artifacts_absent(source_copy)
        _make_malformed_artifact(source_copy, artifact, scenario)

        report_path = report_dir / f"{artifact}-{scenario}.xml"
        stdout_path = report_dir / f"{artifact}-{scenario}.stdout.txt"
        stderr_path = report_dir / f"{artifact}-{scenario}.stderr.txt"
        nodes = (
            CHO105_MALFORMED_NODES if artifact == "cho105" else GATE_E_MALFORMED_NODES
        )
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["PYTHONPATH"] = str(source_copy / "src")
        command = (
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "--strict-markers",
            f"--junitxml={report_path}",
            *nodes,
        )
        try:
            completed = subprocess.run(
                command,
                cwd=source_copy,
                env=environment,
                text=True,
                capture_output=True,
                timeout=timeout_seconds,
            )
        except subprocess.TimeoutExpired as error:
            raise CIContractError(
                f"{artifact}/{scenario} probe exceeded {timeout_seconds} seconds"
            ) from error
        stdout_path.write_text(completed.stdout, encoding="utf-8", newline="\n")
        stderr_path.write_text(completed.stderr, encoding="utf-8", newline="\n")
        if completed.returncode != 1:
            raise CIContractError(
                f"{artifact}/{scenario} expected pytest exit 1, observed "
                f"{completed.returncode}; see {stdout_path} and {stderr_path}"
            )
        contract = "malformed-cho105" if artifact == "cho105" else "malformed-gate-e"
        check_junit_contract(report_path, contract)


def probe_malformed_presence(
    *,
    repository: Path,
    work_root: Path,
    report_dir: Path,
    timeout_seconds: float,
) -> None:
    """Run every malformed-presence case in its own disposable source copy."""

    repository = repository.absolute()
    assert_artifacts_absent(repository)
    inventory = _git_source_inventory(repository)
    work_root.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    for scenario in CHO105_SCENARIOS:
        _run_malformed_case(
            repository=repository,
            inventory=inventory,
            work_root=work_root,
            report_dir=report_dir,
            artifact="cho105",
            scenario=scenario,
            timeout_seconds=timeout_seconds,
        )
    for scenario in GATE_E_SCENARIOS:
        _run_malformed_case(
            repository=repository,
            inventory=inventory,
            work_root=work_root,
            report_dir=report_dir,
            artifact="gate-e",
            scenario=scenario,
            timeout_seconds=timeout_seconds,
        )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    absent = subparsers.add_parser(
        "assert-absent",
        help="require genuine absence of both canonical external artifacts",
    )
    absent.add_argument("--root", type=Path, required=True)

    junit = subparsers.add_parser(
        "check-junit",
        help="validate an exact named JUnit outcome contract",
    )
    junit.add_argument("--junit", type=Path, required=True)
    junit.add_argument(
        "--contract",
        choices=(
            "source-full",
            "source-artifact-slice",
            "symlink",
            "artifact-slice",
            "artifact-full",
            "experiment016-linux",
            "experiment016-full-linux",
            "experiment016-isolation-unit",
            "malformed-cho105",
            "malformed-gate-e",
        ),
        required=True,
    )

    isolation_receipt = subparsers.add_parser(
        "build-isolation-unit-receipt",
        help=(
            "write a non-authoritative source-only receipt for the "
            "Experiment016 isolation unit gate"
        ),
    )
    isolation_receipt.add_argument("--root", type=Path, required=True)
    isolation_receipt.add_argument("--junit", type=Path, required=True)
    isolation_receipt.add_argument("--output", type=Path, required=True)

    malformed = subparsers.add_parser(
        "probe-malformed",
        help="exercise fail-closed malformed states in disposable source copies",
    )
    malformed.add_argument("--root", type=Path, required=True)
    malformed.add_argument("--work-root", type=Path, required=True)
    malformed.add_argument("--report-dir", type=Path, required=True)
    malformed.add_argument(
        "--case-timeout-seconds",
        type=float,
        default=120.0,
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _build_parser().parse_args(argv)
    try:
        if arguments.command == "assert-absent":
            assert_artifacts_absent(arguments.root)
        elif arguments.command == "check-junit":
            report = check_junit_contract(arguments.junit, arguments.contract)
            print(
                "JUnit contract passed: "
                f"tests={report.tests} passed={report.passed} "
                f"failures={report.failures} errors={report.errors} "
                f"skipped={report.skipped}"
            )
        elif arguments.command == "build-isolation-unit-receipt":
            receipt = build_isolation_unit_receipt(
                repository=arguments.root,
                junit=arguments.junit,
                output=arguments.output,
            )
            print(
                "non-authoritative isolation-unit receipt written: "
                f"sources={len(receipt['source_files'])} output={arguments.output}"
            )
        elif arguments.command == "probe-malformed":
            if arguments.case_timeout_seconds <= 0:
                raise CIContractError("case timeout must be positive")
            probe_malformed_presence(
                repository=arguments.root,
                work_root=arguments.work_root,
                report_dir=arguments.report_dir,
                timeout_seconds=arguments.case_timeout_seconds,
            )
            print("all malformed-presence contracts passed")
        else:  # pragma: no cover - argparse enforces the command choices.
            raise CIContractError(f"unsupported command: {arguments.command}")
    except CIContractError as error:
        print(f"CI artifact contract failed: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
