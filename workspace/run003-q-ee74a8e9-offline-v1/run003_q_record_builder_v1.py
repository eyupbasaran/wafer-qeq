#!/usr/bin/env python3
"""Build and self-validate the canonical compiler-free M4 Run003 Q record."""

from __future__ import annotations

import argparse
import copy
from datetime import UTC, datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tarfile
from typing import Any


GOVERNANCE_COMMIT = "ee74a8e959ccf388c71ceaf0d1c0242b3cd40ef2"
SOURCE_COMMIT = "0090e7e9ee160f5043a8736be4e5d71e0b3ed7cc"
SOURCE_TREE = "14effb7865dc80c1912ac680e54fe5f66e9c461b"
SOURCE_PARENT = "0cd4f62da6f207b18277af65913c65fb2d396487"
BRANCH = "agent/m4-sparse-multicast-v2"
ACTIVATION_DATE = "2026-09-03"


class QualificationError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise QualificationError(message)


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_bytes(path: Path, *, label: str) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise QualificationError(
            f"cannot open {label} without following symlinks: {path}"
        ) from exc
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            fail(f"{label} is not a single-link regular file: {path}")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        payload = b"".join(chunks)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    if tuple(getattr(before, field) for field in fields) != tuple(
        getattr(after, field) for field in fields
    ):
        fail(f"{label} changed while read: {path}")
    if len(payload) != before.st_size:
        fail(f"{label} size changed while read: {path}")
    return payload


def load_json(path: Path, *, label: str, canonical_required: bool = True) -> dict[str, Any]:
    payload = stable_bytes(path, label=label)
    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=reject_duplicates,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise QualificationError(f"{label} is not strict ASCII JSON") from exc
    if type(value) is not dict:
        fail(f"{label} root is not an object")
    if canonical_required and canonical(value) != payload:
        fail(f"{label} is not canonical JSON")
    return value


def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            fail(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    fail(f"non-finite JSON constant: {value}")


def write_new(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite: {path}")
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0),
        0o600,
    )
    try:
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                fail(f"short write: {path}")
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        fail(f"cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class HardenedGit:
    """GitReader with a closed configuration and hook environment."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.environment = {
            "HOME": "/nonexistent",
            "PATH": "/usr/bin:/bin",
            "LC_ALL": "C",
            "LANG": "C",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_NO_REPLACE_OBJECTS": "1",
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_PAGER": "cat",
        }

    def data(self, *arguments: str) -> bytes:
        try:
            return subprocess.check_output(
                [
                    "/usr/bin/git",
                    "-c",
                    "core.hooksPath=/dev/null",
                    "-c",
                    "core.fsmonitor=false",
                    "-c",
                    "core.untrackedCache=false",
                    *arguments,
                ],
                cwd=self.root,
                env=self.environment,
                stderr=subprocess.DEVNULL,
            )
        except (OSError, subprocess.CalledProcessError) as exc:
            raise QualificationError(
                f"git command failed: {' '.join(arguments)}"
            ) from exc

    def text(self, *arguments: str) -> str:
        try:
            return self.data(*arguments).decode("utf-8", errors="strict").strip()
        except UnicodeDecodeError as exc:
            raise QualificationError(
                f"git output is not UTF-8: {' '.join(arguments)}"
            ) from exc


def verify_git_custody(root: Path, gate: Any, git: HardenedGit) -> None:
    if git.text("rev-parse", "HEAD^{commit}") != GOVERNANCE_COMMIT:
        fail("repository HEAD differs from sealed governance commit")
    if git.text("branch", "--show-current") != BRANCH:
        fail("repository branch differs")
    if git.text("status", "--porcelain=v1", "--untracked-files=all"):
        fail("repository worktree is not clean")
    if git.text("rev-parse", f"{GOVERNANCE_COMMIT}^") != SOURCE_COMMIT:
        fail("G is not an immediate child of S")
    if git.text("rev-parse", f"{SOURCE_COMMIT}^{{tree}}") != SOURCE_TREE:
        fail("S tree differs")
    if git.text("rev-parse", f"{SOURCE_COMMIT}^") != SOURCE_PARENT:
        fail("S parent differs")
    g_parents = git.text("rev-list", "--parents", "-n", "1", GOVERNANCE_COMMIT).split()
    if g_parents != [GOVERNANCE_COMMIT, SOURCE_COMMIT]:
        fail("G parent cardinality differs")
    g_paths = set(
        filter(
            None,
            git.text(
                "diff-tree",
                "--no-commit-id",
                "--name-only",
                "-r",
                GOVERNANCE_COMMIT,
            ).splitlines(),
        )
    )
    if g_paths != set(gate.G_STAGE_PATHS):
        fail("G changed-path allowlist differs")
    s_paths = set(
        filter(
            None,
            git.text(
                "diff-tree",
                "--no-commit-id",
                "--name-only",
                "-r",
                SOURCE_COMMIT,
            ).splitlines(),
        )
    )
    if s_paths != set(gate.SOURCE_CHANGED_PATHS):
        fail("S changed-path allowlist differs")


def snapshot_control(path: Path) -> dict[str, object]:
    metadata = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        fail("host-home control is not a single-link regular non-symlink")
    payload = stable_bytes(path, label="host-home control")
    return {
        "bytes": len(payload),
        "sha256": sha256(payload),
        "device_inode": f"{metadata.st_dev}:{metadata.st_ino}",
        "mode": f"{stat.S_IMODE(metadata.st_mode):04o}",
        "present": True,
        "symlink": False,
        "type": "regular",
    }


def gate_e_regression(root: Path, gate: Any, audit: Any) -> dict[str, object]:
    archive_path = root / gate.GATE_E_RELATIVE
    pattern = re.compile(
        r"m3-geometry-batching-campaign-v4/compiled/(r[1-6])/bin/out_(\d+)_0[.]elf"
    )
    corrected = audit.EXPECTED_TASKS
    checked = 0
    assertions = 0
    old_r2_failures = 0
    observed: set[tuple[str, int]] = set()
    with tarfile.open(archive_path, "r:gz") as archive:
        for member in archive.getmembers():
            match = pattern.fullmatch(member.name)
            if match is None:
                continue
            geometry, rank_text = match.groups()
            rank = int(rank_text)
            observed.add((geometry, rank))
            extracted = archive.extractfile(member)
            if extracted is None:
                fail("Gate-E ELF cannot be read")
            parsed = audit.ELF._parse_elf(
                extracted.read(),
                label=f"{geometry}-rank{rank}",
                expected_fabric_dimensions=None,
            )
            symbols = audit.ELF._parse_symbols(parsed)
            table = parsed.sections_by_name[".task_table"]
            for symbol_name, task_id in corrected:
                matches = [symbol for symbol in symbols if symbol.name == symbol_name]
                if len(matches) != 1:
                    fail("corrected Gate-E task symbol is not unique")
                symbol = matches[0]
                if not (
                    symbol.binding == 0
                    and symbol.symbol_type == 2
                    and symbol.section_index == table.index
                    and symbol.value == table.address + task_id * 16
                    and symbol.size_bytes == 16
                ):
                    fail("corrected Gate-E task assertion failed")
                assertions += 1
            if geometry == "r2":
                implementation = [
                    symbol
                    for symbol in symbols
                    if symbol.name == "reduce_mod.f_send_ctrl"
                ]
                if len(implementation) != 1:
                    fail("historical Gate-E implementation symbol is not unique")
                symbol = implementation[0]
                if not (
                    symbol.binding == 0
                    and symbol.symbol_type == 2
                    and symbol.section_index == table.index
                    and symbol.value == table.address + 17 * 16
                    and symbol.size_bytes == 16
                ):
                    old_r2_failures += 1
            checked += 1
    expected_paths = {
        (f"r{geometry}", rank)
        for geometry in range(1, 7)
        for rank in range(105)
    }
    result = {
        "authenticated_program_elfs_checked": checked,
        "corrected_seven_task_assertions_checked": assertions,
        "corrected_assertions_failed": 0,
        "historical_r2_selector_failures": f"{old_r2_failures}/105",
        "attempt004_exact_elf_directly_rechecked": False,
    }
    if observed != expected_paths or result != gate.EXPECTED_GATE_E_REGRESSION:
        fail("Gate-E regression result differs")
    return result


def verify_inputs(
    root: Path, gate: Any, audit: Any, git: HardenedGit
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    fixture = gate._snapshot(root / gate.INACTIVE_FIXTURE_RELATIVE, label="inactive fixture")
    inactive = gate._load_inactive_fixture(fixture)
    live = gate._snapshot(root / gate.RECEIPT_RELATIVE, label="live inactive receipt")
    if live.data != fixture.data:
        fail("G live receipt differs from inactive fixture")
    paths = {
        "amendment": root / gate.AMENDMENT_RELATIVE,
        "auditor": root / gate.AUDITOR_RELATIVE,
        "symbol_fixture": root / gate.SYMBOL_FIXTURE_RELATIVE,
        "prior_receipt": root / gate.PRIOR_RECEIPT_RELATIVE,
        "gate": root / gate.GATE_RELATIVE,
        "wrapper": root / gate.WRAPPER_RELATIVE,
        "gate_e": root / gate.GATE_E_RELATIVE,
        "attempt004_closure": root.parent / gate.ATTEMPT004_CLOSURE_NAME,
        "attempt004_verifier": root.parent / gate.ATTEMPT004_VERIFIER_NAME,
        "attempt004_archive": root.parent / gate.ATTEMPT004_ARCHIVE_NAME,
    }
    snapshots = {
        key: gate._snapshot(path, label=key) for key, path in paths.items()
    }
    snapshots["inactive_fixture"] = fixture
    bindings = inactive["bindings"]
    for key, relative, binding_key in (
        ("amendment", gate.AMENDMENT_RELATIVE, "amendment_4"),
        ("auditor", gate.AUDITOR_RELATIVE, "corrected_compile_auditor"),
        ("symbol_fixture", gate.SYMBOL_FIXTURE_RELATIVE, "literal_symbol_fixture"),
        ("prior_receipt", gate.PRIOR_RECEIPT_RELATIVE, "prior_run002_activation_repair_receipt"),
    ):
        expected = bindings[binding_key]
        gate._verify_binding(
            snapshots[key],
            {name: expected[name] for name in ("path", "bytes", "sha256")},
            relative=relative,
            label=key,
        )
    for key, binding_key in (
        ("attempt004_closure", "attempt004_failure_closure"),
        ("attempt004_verifier", "attempt004_failure_verifier"),
        ("attempt004_archive", "attempt004_curated_terminal_archive"),
    ):
        expected = bindings[binding_key]
        if (
            expected.get("location_policy") != "sibling-of-repository-root"
            or expected.get("sibling_filename") != paths[key].name
            or snapshots[key].size != expected.get("bytes")
            or snapshots[key].sha256 != expected.get("sha256")
        ):
            fail(f"external binding differs: {key}")
    gate_e_binding = bindings["gate_e_archive"]
    if (
        snapshots["gate_e"].size != gate_e_binding["bytes"]
        or snapshots["gate_e"].sha256 != gate_e_binding["sha256"]
    ):
        fail("Gate-E archive identity differs")
    closure = gate._strict_json(
        snapshots["attempt004_closure"], label="Attempt004 closure", canonical=False
    )
    gate._validate_attempt004_closure(closure)
    archive_contents = gate._validate_attempt004_archive_bytes(
        snapshots["attempt004_archive"].data
    )
    gate._validate_attempt004_archive_semantics(archive_contents)
    symbol_record = gate._strict_json(
        snapshots["symbol_fixture"], label="symbol fixture", canonical=False
    )
    gate._validate_symbol_fixture(symbol_record, gate_e_binding)
    prior = gate._strict_json(
        snapshots["prior_receipt"], label="prior Run002 receipt", canonical=True
    )
    if (
        prior.get("status") != gate.ACTIVE_STATUS
        or prior.get("execution_scope", {}).get("campaign_id") != "m4-v2-run-002"
        or prior.get("authority", {}).get("physical_wse3_execution_authorized")
        is not False
    ):
        fail("prior Run002 receipt semantics differ")

    dataset_dir = root / "data/generated/lammps-reaxff-cho105-exact-v1"
    dataset_names = {
        "manifest_sha256": "manifest.json",
        "arrays_sha256": "arrays.npz",
        "source_evidence_sha256": "source-evidence.npz",
    }
    dataset = inactive["execution_scope"]["dataset"]
    dataset_observed: dict[str, dict[str, object]] = {}
    for key, name in dataset_names.items():
        payload = stable_bytes(dataset_dir / name, label=f"dataset {name}")
        digest = sha256(payload)
        if digest != dataset[key]:
            fail(f"dataset digest differs: {name}")
        dataset_observed[name] = {"bytes": len(payload), "sha256": digest}

    expected_inputs = gate._expected_q_inputs(
        inactive=inactive,
        snapshots=snapshots,
        git=git,
        governance_commit=GOVERNANCE_COMMIT,
    )
    regression = gate_e_regression(root, gate, audit)
    verification = {
        "schema": "waferqeq.m4-run003-q-source-verification.v1",
        "version": 1,
        "status": "all-source-bindings-and-offline-regressions-passed",
        "governance_commit": GOVERNANCE_COMMIT,
        "dataset_members": dataset_observed,
        "gate_e_offline_regression": regression,
        "attempt004_terminal": copy.deepcopy(
            gate.EXPECTED_ATTEMPT004_TERMINAL_QUALIFICATION
        ),
        "attempt004_verifier_executed": False,
        "observations": copy.deepcopy(gate.Q_OBSERVATIONS),
    }
    return inactive, expected_inputs, verification


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--mount-record", type=Path, required=True)
    parser.add_argument("--control-before", type=Path, required=True)
    parser.add_argument("--control-after", type=Path, required=True)
    parser.add_argument("--unbound-control", type=Path, required=True)
    parser.add_argument("--absence-record", type=Path, required=True)
    parser.add_argument("--pre-census", type=Path, required=True)
    parser.add_argument("--post-census", type=Path, required=True)
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--persistence-inside", type=Path, required=True)
    parser.add_argument("--qualified-output", type=Path, required=True)
    parser.add_argument("--host-oracle", type=Path, required=True)
    parser.add_argument("--sdk-inventory-actual", type=Path, required=True)
    parser.add_argument("--sdk-inventory-expected", type=Path, required=True)
    parser.add_argument("--source-verification-output", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    root = args.repo_root.resolve(strict=True)
    gate = load_module(
        "_run003_q_gate",
        root / "experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py",
    )
    audit = load_module(
        "_run003_q_audit",
        root / "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py",
    )
    git = HardenedGit(root)
    verify_git_custody(root, gate, git)
    inactive, expected_inputs, source_verification = verify_inputs(root, gate, audit, git)

    actual_inventory = stable_bytes(args.sdk_inventory_actual, label="actual SDK inventory")
    expected_inventory = stable_bytes(args.sdk_inventory_expected, label="Gate-E SDK inventory")
    if actual_inventory != expected_inventory:
        fail("installed SDK inventory differs from authenticated Gate-E inventory")

    mount = load_json(args.mount_record, label="container mount record")
    if (
        mount.get("status") != "container-isolation-and-readonly-binds-passed"
        or mount.get("governance_commit") != GOVERNANCE_COMMIT
        or mount.get("readonly_bind_write_denials")
        != list(gate.EXPECTED_READONLY_BIND_WRITE_DENIALS)
        or mount.get("container_home_isolated") is not True
        or mount.get("host_home_exposed") is not False
        or mount.get("unbound_control_inside_visible") is not False
    ):
        fail("container probe result differs")
    repo_bind = mount.get("repository_root_pwd_bind")
    if (
        type(repo_bind) is not dict
        or repo_bind.get("mode") != "rw"
        or repo_bind.get("mountinfo_exact_target") is not True
    ):
        fail("repository-root PWD bind evidence differs")

    before_record = load_json(args.control_before, label="control-before snapshot")
    if set(before_record) != {"snapshot"}:
        fail("control-before record keys differ")
    before = before_record["snapshot"]
    after_record = load_json(args.control_after, label="control-after snapshot")
    if set(after_record) != {"snapshot"}:
        fail("control-after record keys differ")
    recorded_after = after_record["snapshot"]
    after = snapshot_control(args.unbound_control)
    if before != recorded_after or recorded_after != after:
        fail("host-home control changed during contained-home probe")
    home = copy.deepcopy(mount.get("contained_home_mount"))
    if type(home) is not dict:
        fail("contained-home mount evidence is absent")
    home["host_home_control"] = {
        "path": str(args.unbound_control),
        "inside_visible": False,
        "host_unchanged_after_probe": True,
        "before": before,
        "after": after,
    }

    absence = load_json(args.absence_record, label="Run003 absence record")
    pre = load_json(args.pre_census, label="pre process census")
    post = load_json(args.post_census, label="post process census")
    persistence_inside = load_json(
        args.persistence_inside, label="inside-container persistence identity"
    )
    expected_persistence_keys = {"focused_tests_junit", "qualified_output_probe"}
    if set(persistence_inside) != expected_persistence_keys:
        fail("inside-container persistence keys differ")

    junit_payload = stable_bytes(args.junit, label="focused JUnit")
    qualified_payload = stable_bytes(args.qualified_output, label="qualified-output probe")
    host_identities = {
        "focused_tests_junit": {
            "bytes": len(junit_payload),
            "sha256": sha256(junit_payload),
        },
        "qualified_output_probe": {
            "bytes": len(qualified_payload),
            "sha256": sha256(qualified_payload),
        },
    }
    if persistence_inside != host_identities:
        fail("inside/host persistence identities differ")
    junit_result = audit.verify_junit(args.junit)
    if junit_result != {"tests": 667, "failures": 0, "errors": 0, "skipped": 0}:
        fail("focused JUnit is not exactly 667/667 all-pass")

    oracle = load_json(args.host_oracle, label="host oracle", canonical_required=False)
    observed_oracle = {
        "status": oracle.get("status"),
        "schedule_fingerprint_sha256": oracle.get("schedule_fingerprint_sha256"),
        "expected_ap_sha256": oracle.get("expected_ap_sha256"),
        "payload_word_hops": {
            "P": oracle.get("arms", {}).get("packed_exact", {}).get("global_audit_sums", {}).get("payload_words"),
            "S": oracle.get("arms", {}).get("packed_sparse", {}).get("global_audit_sums", {}).get("payload_words"),
        },
        "physical_send_operations": {
            "P": oracle.get("arms", {}).get("packed_exact", {}).get("global_audit_sums", {}).get("physical_send_operations"),
            "S": oracle.get("arms", {}).get("packed_sparse", {}).get("global_audit_sums", {}).get("physical_send_operations"),
        },
    }
    if observed_oracle != gate.EXPECTED_HOST_ORACLE:
        fail("host oracle differs")

    now = datetime.now(UTC).replace(microsecond=0)
    recorded = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    if recorded[:10] != ACTIVATION_DATE:
        fail("actual UTC date is outside the frozen qualification date")

    receipt = copy.deepcopy(inactive)
    receipt["freeze_date_utc"] = ACTIVATION_DATE
    receipt["execution_scope"]["authorized_host"] = copy.deepcopy(
        gate.EXPECTED_AUTHORIZED_HOST
    )
    receipt["bindings"]["run003_governance_commit"] = GOVERNANCE_COMMIT

    def persisted(identity: dict[str, object]) -> dict[str, object]:
        return {
            "inside_bytes": identity["bytes"],
            "inside_sha256": identity["sha256"],
            "host_bytes": identity["bytes"],
            "host_sha256": identity["sha256"],
            "persisted": True,
            "host_rehashed": True,
        }

    record = {
        "schema": gate.Q_SCHEMA,
        "version": 1,
        "status": gate.Q_STATUS,
        "recorded_utc": recorded,
        "claim_boundary": gate.Q_CLAIM_BOUNDARY,
        "authority": gate._q_authority(inactive),
        "source": {
            "branch": BRANCH,
            "amendment_source_commit": SOURCE_COMMIT,
            "governance_commit": GOVERNANCE_COMMIT,
        },
        "host": {
            **gate.EXPECTED_AUTHORIZED_HOST,
            "sdk_artifact_path": gate.SDK_ARTIFACT_PATH,
            "sdk_artifact_sha256": gate.SDK_ARTIFACT_SHA256,
            "cs_python_sha256": gate.CS_PYTHON_SHA256,
            "cslc_sha256": gate.CSLC_SHA256,
            "sdk_debug_shell_sha256": gate.SDK_DEBUG_SHELL_SHA256,
            "container_home_isolated": True,
            "host_home_exposed": False,
        },
        "inputs": expected_inputs,
        "qualification": {
            "bash_syntax_passed": True,
            "source_bindings_verified": True,
            "git_custody_verified": True,
            "host_identity_verified": True,
            "attempt004_terminal": copy.deepcopy(
                gate.EXPECTED_ATTEMPT004_TERMINAL_QUALIFICATION
            ),
            "gate_e_offline_regression": source_verification[
                "gate_e_offline_regression"
            ],
            "dataset_rehash": {
                "binding": copy.deepcopy(expected_inputs["dataset"]),
                "manifest_rehashed": True,
                "arrays_rehashed": True,
                "source_evidence_rehashed": True,
            },
            "host_oracle": observed_oracle,
            "sdk_inventory": copy.deepcopy(gate.EXPECTED_SDK_INVENTORY),
            "container_isolation": copy.deepcopy(gate.EXPECTED_CONTAINER_ISOLATION),
            "contained_home_mount_evidence": home,
            "readonly_bind_write_denials": mount[
                "readonly_bind_write_denials"
            ],
            "persistence": {
                "both_persisted_and_host_rehashed": True,
                "focused_tests_junit": persisted(
                    host_identities["focused_tests_junit"]
                ),
                "qualified_output_probe": persisted(
                    host_identities["qualified_output_probe"]
                ),
            },
            "run003_absence": absence,
            "live_process_census": {
                "pattern_classes": copy.deepcopy(
                    list(gate.EXPECTED_PROCESS_PATTERNS)
                ),
                "pre": pre,
                "post": post,
                "both_zero_relevant_processes": True,
            },
            "focused_tests": {
                "modules": list(gate.EXPECTED_FOCUSED_MODULES),
                "tests": {
                    "count": 667,
                    "failures": 0,
                    "errors": 0,
                    "skipped": 0,
                },
                "junit": host_identities["focused_tests_junit"],
            },
        },
        "observations": copy.deepcopy(gate.Q_OBSERVATIONS),
    }
    gate._validate_qualification(
        record,
        receipt=receipt,
        inactive=inactive,
        expected_inputs=expected_inputs,
    )

    source_verification.update(
        {
            "recorded_utc": recorded,
            "sdk_inventory": {
                "actual_bytes": len(actual_inventory),
                "actual_sha256": sha256(actual_inventory),
                "authenticated_gate_e_bytes": len(expected_inventory),
                "authenticated_gate_e_sha256": sha256(expected_inventory),
                "byte_equal": True,
                "entry_count": len(actual_inventory.splitlines()),
            },
            "focused_junit": host_identities["focused_tests_junit"],
            "host_oracle": observed_oracle,
        }
    )
    verification_payload = canonical(source_verification)
    write_new(args.source_verification_output, verification_payload)
    payload = canonical(record)
    write_new(args.output, payload)
    print(
        "RESULT_JSON="
        + canonical(
            {
                "status": "run003-preactivation-q-built-and-self-validated",
                "q_bytes": len(payload),
                "q_sha256": sha256(payload),
                "source_verification_bytes": len(verification_payload),
                "source_verification_sha256": sha256(verification_payload),
            }
        ).decode("ascii").rstrip("\n")
    )


if __name__ == "__main__":
    main()
