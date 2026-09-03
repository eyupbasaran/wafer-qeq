from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT / "experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py"
)
SPEC = importlib.util.spec_from_file_location("m4_run003_activation_gate", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
GATE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = GATE
SPEC.loader.exec_module(GATE)

G_COMMIT = "1" * 40
Q_COMMIT = "2" * 40
A_COMMIT = "3" * 40
ZERO_DIGEST = "0" * 64
INACTIVE_PAYLOAD = (ROOT / GATE.INACTIVE_FIXTURE_RELATIVE).read_bytes()
INACTIVE = json.loads(INACTIVE_PAYLOAD.decode("ascii"))


def _canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def _snapshot(payload: bytes, name: str = "fixture.json") -> object:
    return GATE.Snapshot(
        path=Path(name),
        data=payload,
        sha256=hashlib.sha256(payload).hexdigest(),
        size=len(payload),
        mode=0o100400,
        nlink=1,
    )


def _binding(payload: bytes, path: str) -> dict[str, object]:
    return {
        "path": path,
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def _active_receipt(
    *,
    gate_payload: bytes = b"gate\n",
    wrapper_payload: bytes = b"wrapper\n",
    qualification_payload: bytes = b"qualification\n",
) -> dict[str, object]:
    record = copy.deepcopy(INACTIVE)
    record.update(
        {
            "status": GATE.ACTIVE_STATUS,
            "freeze_date_utc": "2026-09-03",
            "owner_approval": copy.deepcopy(GATE.EXPECTED_OWNER_APPROVAL),
            "authority": GATE._active_authority(INACTIVE),
            "execution_scope": GATE._active_scope(
                INACTIVE,
                copy.deepcopy(GATE.EXPECTED_AUTHORIZED_HOST),
            ),
            "nonclaims": GATE._active_nonclaims(INACTIVE),
            "claim_boundary": GATE.ACTIVE_CLAIM_BOUNDARY,
        }
    )
    bindings = record["bindings"]
    assert type(bindings) is dict
    bindings.update(
        {
            "run003_governance_commit": G_COMMIT,
            "qualification_custody_commit": Q_COMMIT,
            "activation_parent_commit": Q_COMMIT,
            "run003_activation_gate": _binding(gate_payload, GATE.GATE_RELATIVE),
            "run003_wrapper": _binding(wrapper_payload, GATE.WRAPPER_RELATIVE),
            "run003_preactivation_qualification": _binding(
                qualification_payload,
                GATE.PREACTIVATION_RELATIVE,
            ),
        }
    )
    record["historical_inactive_amendment4"] = {
        "path": GATE.INACTIVE_FIXTURE_RELATIVE,
        "bytes": GATE.INACTIVE_RECEIPT_BYTES,
        "sha256": GATE.INACTIVE_RECEIPT_SHA256,
        "git_blob_oid": GATE.INACTIVE_RECEIPT_GIT_BLOB,
        "source_commit": G_COMMIT,
        "record": copy.deepcopy(INACTIVE),
    }
    return record


def _persisted_probe(bytes_count: int, digest: str) -> dict[str, object]:
    return {
        "inside_bytes": bytes_count,
        "inside_sha256": digest,
        "host_bytes": bytes_count,
        "host_sha256": digest,
        "persisted": True,
        "host_rehashed": True,
    }


def _qualification(
    receipt: dict[str, object],
    expected_inputs: dict[str, object],
) -> dict[str, object]:
    junit = {"bytes": 1234, "sha256": "a" * 64}
    raw_mountinfo = (
        "576 486 0:50 /home/ubuntu /home/ubuntu rw,nosuid,nodev,relatime "
        "master:367 - tmpfs tmpfs rw,size=65536k,uid=1000,gid=1000,inode64"
    )
    control_snapshot = {
        "bytes": 41,
        "sha256": "c" * 64,
        "device_inode": "66305:300609",
        "mode": "0400",
        "present": True,
        "symlink": False,
        "type": "regular",
    }
    host = receipt["execution_scope"]
    assert type(host) is dict and type(host["authorized_host"]) is dict
    return {
        "schema": GATE.Q_SCHEMA,
        "version": 1,
        "status": GATE.Q_STATUS,
        "recorded_utc": "2026-09-03T12:00:00Z",
        "claim_boundary": GATE.Q_CLAIM_BOUNDARY,
        "authority": GATE._q_authority(INACTIVE),
        "source": {
            "branch": GATE.BRANCH,
            "amendment_source_commit": GATE.SOURCE_COMMIT,
            "governance_commit": G_COMMIT,
        },
        "host": {
            **host["authorized_host"],
            "sdk_artifact_path": GATE.SDK_ARTIFACT_PATH,
            "sdk_artifact_sha256": GATE.SDK_ARTIFACT_SHA256,
            "cs_python_sha256": GATE.CS_PYTHON_SHA256,
            "cslc_sha256": GATE.CSLC_SHA256,
            "sdk_debug_shell_sha256": GATE.SDK_DEBUG_SHELL_SHA256,
            "container_home_isolated": True,
            "host_home_exposed": False,
        },
        "inputs": copy.deepcopy(expected_inputs),
        "qualification": {
            "bash_syntax_passed": True,
            "source_bindings_verified": True,
            "git_custody_verified": True,
            "host_identity_verified": True,
            "attempt004_terminal": copy.deepcopy(
                GATE.EXPECTED_ATTEMPT004_TERMINAL_QUALIFICATION
            ),
            "gate_e_offline_regression": copy.deepcopy(
                GATE.EXPECTED_GATE_E_REGRESSION
            ),
            "dataset_rehash": {
                "binding": copy.deepcopy(expected_inputs["dataset"]),
                "manifest_rehashed": True,
                "arrays_rehashed": True,
                "source_evidence_rehashed": True,
            },
            "host_oracle": copy.deepcopy(GATE.EXPECTED_HOST_ORACLE),
            "sdk_inventory": copy.deepcopy(GATE.EXPECTED_SDK_INVENTORY),
            "container_isolation": copy.deepcopy(
                GATE.EXPECTED_CONTAINER_ISOLATION
            ),
            "contained_home_mount_evidence": {
                "raw_line": raw_mountinfo,
                "raw_line_sha256": hashlib.sha256(raw_mountinfo.encode()).hexdigest(),
                "mount_id": 576,
                "parent_id": 486,
                "major_minor": "0:50",
                "root": "/home/ubuntu",
                "mount_point": "/home/ubuntu",
                "mount_options": ["rw", "nosuid", "nodev", "relatime"],
                "optional_fields": ["master:367"],
                "filesystem_type": "tmpfs",
                "mount_source": "tmpfs",
                "super_options": [
                    "rw",
                    "size=65536k",
                    "uid=1000",
                    "gid=1000",
                    "inode64",
                ],
                "host_home_control": {
                    "path": (
                        "/home/ubuntu/waferqeq-run003-unbound-control-"
                        "0123456789ab.txt"
                    ),
                    "inside_visible": False,
                    "host_unchanged_after_probe": True,
                    "before": copy.deepcopy(control_snapshot),
                    "after": copy.deepcopy(control_snapshot),
                },
            },
            "readonly_bind_write_denials": copy.deepcopy(
                list(GATE.EXPECTED_READONLY_BIND_WRITE_DENIALS)
            ),
            "persistence": {
                "both_persisted_and_host_rehashed": True,
                "focused_tests_junit": _persisted_probe(1234, "a" * 64),
                "qualified_output_probe": _persisted_probe(321, "b" * 64),
            },
            "run003_absence": {
                "observation_scope": GATE.POINT_IN_TIME_SCOPE,
                "observed_utc": "2026-09-03T11:57:00Z",
                "machine_global_claim": {
                    "path": "/home/ubuntu/.waferqeq-m4-v2-run-003.claim",
                    "exists": False,
                    "symlink": False,
                },
                "results_root": {
                    "path": "results/m4-v2-run-003",
                    "exists": False,
                    "symlink": False,
                },
                "fresh_namespace_created": False,
            },
            "live_process_census": {
                "pattern_classes": copy.deepcopy(list(GATE.EXPECTED_PROCESS_PATTERNS)),
                "pre": {
                    "command": "ps -ww -eo pid=,ppid=,args=",
                    "observation_scope": GATE.POINT_IN_TIME_SCOPE,
                    "observed_utc": "2026-09-03T11:58:00Z",
                    "relevant_process_count": 0,
                    "relevant_processes": [],
                },
                "post": {
                    "command": "ps -ww -eo pid=,ppid=,args=",
                    "observation_scope": GATE.POINT_IN_TIME_SCOPE,
                    "observed_utc": "2026-09-03T11:59:00Z",
                    "relevant_process_count": 0,
                    "relevant_processes": [],
                },
                "both_zero_relevant_processes": True,
            },
            "focused_tests": {
                "modules": list(GATE.EXPECTED_FOCUSED_MODULES),
                "tests": {
                    "count": GATE.EXPECTED_FOCUSED_TEST_COUNT,
                    "failures": 0,
                    "errors": 0,
                    "skipped": 0,
                },
                "junit": junit,
            },
        },
        "observations": copy.deepcopy(GATE.Q_OBSERVATIONS),
    }


class FakeGit:
    def __init__(
        self,
        root: Path,
        *,
        inactive_payload: bytes = INACTIVE_PAYLOAD,
        g_payloads: dict[str, bytes] | None = None,
    ) -> None:
        if g_payloads is None:
            g_payloads = {
                path: inactive_payload
                if path in {GATE.RECEIPT_RELATIVE, GATE.INACTIVE_FIXTURE_RELATIVE}
                else f"G:{path}\n".encode()
                for path in GATE.G_STAGE_PATHS
            }
        self.g_payloads = g_payloads
        self.values: dict[tuple[str, ...], str] = {
            ("rev-parse", "HEAD^{commit}"): A_COMMIT,
            ("rev-parse", "--show-toplevel"): str(root.resolve()),
            ("branch", "--show-current"): GATE.BRANCH,
            ("status", "--porcelain=v1", "--untracked-files=all"): "",
            ("rev-parse", f"{GATE.SOURCE_COMMIT}^{{tree}}"): GATE.SOURCE_TREE,
            ("rev-parse", f"{GATE.SOURCE_COMMIT}^"): GATE.SOURCE_PARENT,
            (
                "rev-list",
                "--parents",
                "-n",
                "1",
                GATE.SOURCE_COMMIT,
            ): f"{GATE.SOURCE_COMMIT} {GATE.SOURCE_PARENT}",
            ("rev-list", "--parents", "-n", "1", G_COMMIT): (
                f"{G_COMMIT} {GATE.SOURCE_COMMIT}"
            ),
            ("rev-list", "--parents", "-n", "1", Q_COMMIT): (
                f"{Q_COMMIT} {G_COMMIT}"
            ),
            ("rev-list", "--parents", "-n", "1", A_COMMIT): (
                f"{A_COMMIT} {Q_COMMIT}"
            ),
            (
                "diff-tree",
                "--no-commit-id",
                "--name-only",
                "--no-renames",
                "-r",
                GATE.SOURCE_COMMIT,
            ): "\n".join(sorted(GATE.SOURCE_CHANGED_PATHS)),
            (
                "diff-tree",
                "--no-commit-id",
                "--name-only",
                "--no-renames",
                "-r",
                G_COMMIT,
            ): "\n".join(sorted(GATE.G_STAGE_PATHS)),
            (
                "diff-tree",
                "--no-commit-id",
                "--name-only",
                "--no-renames",
                "-r",
                Q_COMMIT,
            ): GATE.PREACTIVATION_RELATIVE,
            (
                "diff-tree",
                "--no-commit-id",
                "--name-only",
                "--no-renames",
                "-r",
                A_COMMIT,
            ): GATE.RECEIPT_RELATIVE,
            (
                "rev-parse",
                f"{G_COMMIT}:{GATE.RECEIPT_RELATIVE}",
            ): GATE.INACTIVE_RECEIPT_GIT_BLOB,
            (
                "rev-parse",
                f"{G_COMMIT}:{GATE.INACTIVE_FIXTURE_RELATIVE}",
            ): GATE.INACTIVE_RECEIPT_GIT_BLOB,
        }

    def text(self, *arguments: str) -> str:
        try:
            return self.values[arguments]
        except KeyError as exc:
            raise AssertionError(f"unexpected Git text query: {arguments}") from exc

    def data(self, *arguments: str) -> bytes:
        if len(arguments) == 2 and arguments[0] == "show":
            commit_path = arguments[1]
            prefix = f"{G_COMMIT}:"
            assert commit_path.startswith(prefix)
            return self.g_payloads[commit_path.removeprefix(prefix)]
        return self.text(*arguments).encode()


def _set_path(record: dict[str, object], path: str, value: object) -> None:
    parts = path.split(".")
    current: object = record
    for part in parts[:-1]:
        assert type(current) is dict
        current = current[part]
    assert type(current) is dict
    current[parts[-1]] = value


def test_frozen_inactive_fixture_identity_and_public_contract() -> None:
    assert len(INACTIVE_PAYLOAD) == 7557
    assert hashlib.sha256(INACTIVE_PAYLOAD).hexdigest() == (
        "54b1a973e3f073ef6bec85065d37fb263362549c9a029d66d3445c9eb687ed5e"
    )
    assert GATE.PREACTIVATION_RELATIVE == GATE.QUALIFICATION_RELATIVE
    assert len(GATE.G_STAGE_PATHS) == 8
    assert len(GATE.EXPECTED_FOCUSED_MODULES) == 30
    assert (
        "tests/test_experiment006_m4_run003_post_activation_focused_suite.py"
        not in GATE.EXPECTED_FOCUSED_MODULES
    )
    assert tuple(item["class"] for item in GATE.EXPECTED_PROCESS_PATTERNS) == (
        GATE.EXPECTED_PROCESS_PATTERN_CLASSES
    )


def test_inactive_receipt_fails_before_any_other_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "repository"
    receipt = root / GATE.RECEIPT_RELATIVE
    receipt.parent.mkdir(parents=True)
    receipt.write_bytes(INACTIVE_PAYLOAD)
    calls: list[Path] = []
    real_snapshot = GATE._snapshot

    def recording_snapshot(path: Path, *, label: str) -> object:
        calls.append(path)
        return real_snapshot(path, label=label)

    monkeypatch.setattr(GATE, "_snapshot", recording_snapshot)
    with pytest.raises(GATE.M4Run003ActivationError, match="receipt is inactive"):
        GATE.validate_activation(root)
    assert calls == [receipt]


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        (b'{"a":1,"a":2}\n', "duplicate JSON key"),
        (b'{"a":NaN}\n', "non-finite JSON constant"),
        (b'{"b":1,"a":2}\n', "not canonical JSON"),
        (b'{"a":1}', "not canonical JSON"),
    ],
)
def test_strict_json_rejects_ambiguous_or_noncanonical_bytes(
    payload: bytes,
    message: str,
) -> None:
    with pytest.raises(GATE.M4Run003ActivationError, match=message):
        GATE._strict_json(_snapshot(payload), label="probe", canonical=True)


def test_snapshot_detects_metadata_change_during_single_open(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "race.txt"
    path.write_bytes(b"stable")
    real_fstat = GATE.os.fstat
    calls = 0

    def changing_fstat(descriptor: int) -> object:
        nonlocal calls
        calls += 1
        value = real_fstat(descriptor)
        if calls == 1:
            return value
        fields = {
            name: getattr(value, name)
            for name in (
                "st_dev",
                "st_ino",
                "st_mode",
                "st_nlink",
                "st_uid",
                "st_gid",
                "st_size",
                "st_mtime_ns",
                "st_ctime_ns",
            )
        }
        fields["st_size"] += 1
        return SimpleNamespace(**fields)

    monkeypatch.setattr(GATE.os, "fstat", changing_fstat)
    with pytest.raises(GATE.M4Run003ActivationError, match="changed while read"):
        GATE._snapshot(path, label="racing probe")
    assert calls == 2


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        ("authority.cleanup_authorized", True, "active authority differs"),
        ("authority.scientific_evidence_claimed", True, "active authority differs"),
        ("nonclaims.attempt004_exact_elf_passes_corrected_audit", True, "active nonclaims differ"),
        ("execution_scope.attempt004_artifacts_promotable", True, "active execution scope differs"),
        ("execution_scope.attempt004_claim_or_compiled_tree_salvage_allowed", True, "active execution scope differs"),
        ("terminal_predecessor.claim_or_compiled_tree_reuse_allowed", True, "terminal predecessor differs"),
        ("execution_scope.authorized_host.ssh_target", "ubuntu@127.0.0.1", "authorized host differs"),
        ("historical_inactive_amendment4.source_commit", Q_COMMIT, "historical inactive receipt differs"),
        ("bindings.governance_tests", [], "stable receipt binding differs"),
    ],
)
def test_active_receipt_mutations_fail_closed(
    path: str,
    value: object,
    message: str,
) -> None:
    active = _active_receipt()
    _set_path(active, path, value)
    with pytest.raises(GATE.M4Run003ActivationError, match=message):
        GATE._validate_receipt_shape(active, INACTIVE)


def test_exact_active_receipt_shape_is_accepted() -> None:
    active = _active_receipt()
    assert GATE._validate_receipt_shape(active, INACTIVE) == (
        GATE.ACTIVE_STATUS,
        GATE.EXPECTED_AUTHORIZED_HOST,
    )


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        ("qualification.gate_e_offline_regression.authenticated_program_elfs_checked", 629, "Gate-E offline regression differs"),
        ("qualification.gate_e_offline_regression.corrected_assertions_failed", 1, "Gate-E offline regression differs"),
        ("qualification.gate_e_offline_regression.historical_r2_selector_failures", "104/105", "Gate-E offline regression differs"),
        ("qualification.attempt004_terminal.claim_reuse_allowed", True, "Attempt004 terminal qualification differs"),
        ("qualification.attempt004_terminal.verifier_rehashed_not_executed", False, "Attempt004 terminal qualification differs"),
        ("qualification.dataset_rehash.arrays_rehashed", False, "dataset rehash evidence differs"),
        ("qualification.host_oracle.status", "unknown", "host oracle differs"),
        ("qualification.sdk_inventory.unexpected_inventory_entries", ["other.sif"], "SDK inventory differs"),
        ("qualification.contained_home_mount_evidence.mount_source", "proc", "contained-home decoded mountinfo fields differ"),
        ("qualification.run003_absence.machine_global_claim.exists", True, "run003 claim absence differs"),
        ("qualification.live_process_census.pre.relevant_process_count", 1, "pre-census count differs"),
        ("qualification.focused_tests.tests.skipped", 1, "focused-test count/result differs"),
        ("observations.fabric_simulator_executed", True, "preactivation observations differ"),
    ],
)
def test_preactivation_evidence_mutations_fail_closed(
    path: str,
    value: object,
    message: str,
) -> None:
    assert GATE.EXPECTED_FOCUSED_TEST_COUNT > 0
    active = _active_receipt()
    expected_inputs: dict[str, object] = {
        "dataset": copy.deepcopy(INACTIVE["execution_scope"]["dataset"]),
        "sealed_probe": {"bytes": 1, "path": "probe", "sha256": ZERO_DIGEST},
    }
    qualification = _qualification(active, expected_inputs)
    _set_path(qualification, path, value)
    with pytest.raises(GATE.M4Run003ActivationError, match=message):
        GATE._validate_qualification(
            qualification,
            receipt=active,
            inactive=INACTIVE,
            expected_inputs=expected_inputs,
        )


def test_exact_structured_preactivation_evidence_is_accepted() -> None:
    assert GATE.EXPECTED_FOCUSED_TEST_COUNT > 0
    active = _active_receipt()
    expected_inputs: dict[str, object] = {
        "dataset": copy.deepcopy(INACTIVE["execution_scope"]["dataset"]),
        "sealed_probe": {"bytes": 1, "path": "probe", "sha256": ZERO_DIGEST},
    }
    GATE._validate_qualification(
        _qualification(active, expected_inputs),
        receipt=active,
        inactive=INACTIVE,
        expected_inputs=expected_inputs,
    )


@pytest.mark.parametrize(
    "mutation",
    ["dirty", "wrong-root", "merge-g", "extra-g", "extra-q", "wrong-blob"],
)
def test_git_custody_mutations_fail_closed(tmp_path: Path, mutation: str) -> None:
    root = tmp_path / "repository"
    root.mkdir()
    git = FakeGit(root)
    if mutation == "dirty":
        git.values[("status", "--porcelain=v1", "--untracked-files=all")] = "?? x"
    elif mutation == "wrong-root":
        other = tmp_path / "other"
        other.mkdir()
        git.values[("rev-parse", "--show-toplevel")] = str(other)
    elif mutation == "merge-g":
        git.values[("rev-list", "--parents", "-n", "1", G_COMMIT)] += " " + ("4" * 40)
    elif mutation == "extra-g":
        key = (
            "diff-tree",
            "--no-commit-id",
            "--name-only",
            "--no-renames",
            "-r",
            G_COMMIT,
        )
        git.values[key] += "\nextra.txt"
    elif mutation == "extra-q":
        key = (
            "diff-tree",
            "--no-commit-id",
            "--name-only",
            "--no-renames",
            "-r",
            Q_COMMIT,
        )
        git.values[key] += "\nextra.txt"
    else:
        key = ("rev-parse", f"{G_COMMIT}:{GATE.RECEIPT_RELATIVE}")
        git.values[key] = "4" * 40
    with pytest.raises(GATE.M4Run003ActivationError):
        GATE._validate_git_custody(
            git,
            repository_root=root.resolve(),
            receipt=_active_receipt(),
            inactive_payload=INACTIVE_PAYLOAD,
        )


def test_exact_s_g_q_a_git_custody_is_accepted(tmp_path: Path) -> None:
    root = tmp_path / "repository"
    root.mkdir()
    assert GATE._validate_git_custody(
        FakeGit(root),
        repository_root=root.resolve(),
        receipt=_active_receipt(),
        inactive_payload=INACTIVE_PAYLOAD,
    ) == (GATE.SOURCE_COMMIT, G_COMMIT, Q_COMMIT, A_COMMIT)


@pytest.mark.parametrize("mutation", ["status", "compile", "inventory"])
def test_attempt004_archive_semantic_mutations_fail_closed(mutation: str) -> None:
    archive = GATE._snapshot(
        ROOT.parent / GATE.ATTEMPT004_ARCHIVE_NAME,
        label="Attempt004 archive",
    )
    contents = GATE._validate_attempt004_archive_bytes(archive.data)
    if mutation == "status":
        status = json.loads(contents["transport/status.json"])
        status["wrapper_exit_status"] = 0
        contents["transport/status.json"] = _canonical(status)
    elif mutation == "compile":
        contents["campaign/logs/compile.log"] = contents[
            "campaign/logs/compile.log"
        ].replace(b"Compilation successful", b"Compilation failed")
    else:
        lines = contents["transport/campaign-inventory.jsonl"].splitlines()
        first = json.loads(lines[0])
        first["path"] = "qualification/result.json"
        first["type"] = "file"
        lines[0] = json.dumps(first, sort_keys=True, separators=(",", ":")).encode()
        contents["transport/campaign-inventory.jsonl"] = b"\n".join(lines) + b"\n"
    with pytest.raises(GATE.M4Run003ActivationError):
        GATE._validate_attempt004_archive_semantics(contents)


def test_exact_attempt004_and_literal_gate_e_evidence_validate() -> None:
    archive = GATE._snapshot(
        ROOT.parent / GATE.ATTEMPT004_ARCHIVE_NAME,
        label="Attempt004 archive",
    )
    contents = GATE._validate_attempt004_archive_bytes(archive.data)
    GATE._validate_attempt004_archive_semantics(contents)
    closure = GATE._strict_json(
        GATE._snapshot(
            ROOT.parent / GATE.ATTEMPT004_CLOSURE_NAME,
            label="Attempt004 closure",
        ),
        label="Attempt004 closure",
        canonical=False,
    )
    GATE._validate_attempt004_closure(closure)
    literal = GATE._strict_json(
        GATE._snapshot(
            ROOT / GATE.SYMBOL_FIXTURE_RELATIVE,
            label="literal symbol fixture",
        ),
        label="literal symbol fixture",
        canonical=False,
    )
    GATE._validate_symbol_fixture(literal, INACTIVE["bindings"]["gate_e_archive"])


def _copy_file(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def test_isolated_full_active_gate_is_deterministic(tmp_path: Path) -> None:
    assert GATE.EXPECTED_FOCUSED_TEST_COUNT > 0
    root = tmp_path / "wafer-qeq-m4"
    root.mkdir()
    repository_relatives = (
        GATE.INACTIVE_FIXTURE_RELATIVE,
        GATE.AMENDMENT_RELATIVE,
        GATE.AUDITOR_RELATIVE,
        GATE.SYMBOL_FIXTURE_RELATIVE,
        GATE.PRIOR_RECEIPT_RELATIVE,
        GATE.GATE_RELATIVE,
        GATE.WRAPPER_RELATIVE,
        GATE.GATE_E_RELATIVE,
    )
    for relative in repository_relatives:
        _copy_file(ROOT / relative, root / relative)
    for name in (
        GATE.ATTEMPT004_CLOSURE_NAME,
        GATE.ATTEMPT004_VERIFIER_NAME,
        GATE.ATTEMPT004_ARCHIVE_NAME,
    ):
        _copy_file(ROOT.parent / name, root.parent / name)

    g_payloads = {
        path: INACTIVE_PAYLOAD
        if path in {GATE.RECEIPT_RELATIVE, GATE.INACTIVE_FIXTURE_RELATIVE}
        else (ROOT / path).read_bytes()
        for path in GATE.G_STAGE_PATHS
    }
    git = FakeGit(root, g_payloads=g_payloads)
    gate_payload = (root / GATE.GATE_RELATIVE).read_bytes()
    wrapper_payload = (root / GATE.WRAPPER_RELATIVE).read_bytes()
    active = _active_receipt(
        gate_payload=gate_payload,
        wrapper_payload=wrapper_payload,
    )
    snapshots = {
        "gate": GATE._snapshot(root / GATE.GATE_RELATIVE, label="gate"),
        "wrapper": GATE._snapshot(root / GATE.WRAPPER_RELATIVE, label="wrapper"),
        "inactive_fixture": GATE._snapshot(
            root / GATE.INACTIVE_FIXTURE_RELATIVE,
            label="inactive fixture",
        ),
    }
    expected_inputs = GATE._expected_q_inputs(
        inactive=INACTIVE,
        snapshots=snapshots,
        git=git,
        governance_commit=G_COMMIT,
    )
    qualification = _qualification(active, expected_inputs)
    qualification_payload = _canonical(qualification)
    qualification_path = root / GATE.PREACTIVATION_RELATIVE
    qualification_path.parent.mkdir(parents=True)
    qualification_path.write_bytes(qualification_payload)
    bindings = active["bindings"]
    assert type(bindings) is dict
    bindings["run003_preactivation_qualification"] = _binding(
        qualification_payload,
        GATE.PREACTIVATION_RELATIVE,
    )
    receipt_path = root / GATE.RECEIPT_RELATIVE
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_bytes(_canonical(active))

    first = GATE.validate_activation(root, git=git)
    second = GATE.validate_activation(root, git=git)
    assert first == second
    assert first["status"] == "activation-gate-passed"
    assert first["custody"] == {
        "amendment_source_commit": GATE.SOURCE_COMMIT,
        "run003_governance_commit": G_COMMIT,
        "qualification_custody_commit": Q_COMMIT,
        "activation_commit": A_COMMIT,
    }
    assert GATE._canonical_result(first) == GATE._canonical_result(second)


def test_gate_has_no_compile_runtime_timing_or_old_verifier_execution_surface() -> None:
    source = MODULE_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported_roots = {
        alias.name.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imported_roots.update(
        node.module.split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module is not None
    )
    assert not imported_roots & {
        "cerebras",
        "requests",
        "socket",
        "time",
        "urllib",
    }
    forbidden_calls = {"compile", "eval", "exec", "system", "popen", "Popen", "run"}
    called_names = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    called_attributes = {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert not forbidden_calls & (called_names | called_attributes)
    subprocess_calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "subprocess"
    ]
    assert len(subprocess_calls) == 1
    assert subprocess_calls[0].func.attr == "check_output"
    assert "executes the historical Attempt004 verifier" in source


def test_output_writer_is_canonical_and_refuses_overwrite(tmp_path: Path) -> None:
    payload = GATE._canonical_result({"z": 1, "a": 2})
    assert payload == b'{"a":2,"z":1}\n'
    output = tmp_path / "gate.json"
    GATE._write_new(output, payload)
    assert output.read_bytes() == payload
    with pytest.raises(GATE.M4Run003ActivationError, match="refusing to overwrite"):
        GATE._write_new(output, payload)


def test_cli_exposes_only_fixed_repository_root_and_optional_new_output() -> None:
    parsed = GATE.parse_args(["--repository-root", str(ROOT)])
    assert parsed.repository_root == ROOT
    assert parsed.output is None
    with pytest.raises(SystemExit):
        GATE.parse_args(
            [
                "--repository-root",
                str(ROOT),
                "--receipt",
                "substitute.json",
            ]
        )
