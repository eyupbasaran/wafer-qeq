from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "tools/run_exp016_d0r1_generic_compat_probe.py"
SPEC = importlib.util.spec_from_file_location("exp016_d0r1_compat_runner", RUNNER_PATH)
assert SPEC is not None and SPEC.loader is not None
RUNNER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = RUNNER
SPEC.loader.exec_module(RUNNER)


def _process(
    *,
    exit_status: int = 0,
    stdout: bytes = b"",
    stderr: bytes = b"",
    timed_out: bool = False,
    capture_complete: bool = True,
    output_limit_exceeded: bool = False,
) -> object:
    return RUNNER.ProcessResult(
        started_utc="2026-07-30T00:00:00.000000Z",
        ended_utc="2026-07-30T00:00:00.001000Z",
        duration_ns=1_000_000,
        exit_status=exit_status,
        stdout=stdout,
        stderr=stderr,
        stdout_total_bytes=len(stdout),
        stderr_total_bytes=len(stderr),
        stdout_sha256=hashlib.sha256(stdout).hexdigest(),
        stderr_sha256=hashlib.sha256(stderr).hexdigest(),
        stdout_truncated=False,
        stderr_truncated=False,
        timed_out=timed_out,
        output_limit_exceeded=output_limit_exceeded,
        capture_complete=capture_complete,
        group_termination_attempted=timed_out or output_limit_exceeded,
        group_termination_result=(
            "sigkill-process-group-exited"
            if timed_out or output_limit_exceeded
            else "not-needed"
        ),
    )


def _identity(name: str, digest: str = "a" * 64) -> dict[str, object]:
    return {
        "mode_octal": "0644",
        "path": f"/repo/{name}",
        "resolved_path": f"/repo/{name}",
        "sha256": digest,
        "size_bytes": 10,
    }


CONTROL_ROWS = [
    {
        **copy.deepcopy(record),
        "path": (
            RUNNER.VERSION_PROBE_EXECUTION_PATH
            if record["role"] == "version_probe"
            else record["path"]
        ),
    }
    for record in RUNNER.CONTROL_SPECS
]
SOURCE_ROWS = [
    {
        "mode_octal": "0644",
        "path": (
            f"{RUNNER.EXPECTED_REPOSITORY_ROOT_TEXT}/"
            "experiments/016_generic_csl_backend/d0r1_compat_v1/"
            f"{name}"
        ),
        "relative_path": ("experiments/016_generic_csl_backend/d0r1_compat_v1/" + name),
        "resolved_path": (
            f"{RUNNER.EXPECTED_REPOSITORY_ROOT_TEXT}/"
            "experiments/016_generic_csl_backend/d0r1_compat_v1/"
            f"{name}"
        ),
        "sha256": expected["sha256"],
        "size_bytes": expected["size_bytes"],
    }
    for name, expected in sorted(RUNNER.SOURCE_IDENTITIES.items())
]
REPOSITORY_ROWS = {
    "runner": _identity("runner", "b" * 64),
    "verifier": _identity("verifier", "c" * 64),
}
LAUNCHER_SNAPSHOT = {
    "control_provenance": copy.deepcopy(RUNNER.CONTROL_PROVENANCE),
    "g1l_external_tcb_sha256": RUNNER.G1L_EXTERNAL_TCB_SHA256,
    "sdk_directory": {
        "entries": [],
        "entry_count": 0,
        "root": {
            "device": 1,
            "inode": 2,
            "mode_octal": "0755",
            "path": RUNNER.SDK_DIRECTORY_TEXT,
            "resolved_path": RUNNER.SDK_DIRECTORY_TEXT,
            "uid": 1000,
        },
        "tree_sha256": RUNNER._sha(RUNNER._canonical([])),
    },
    "sdk_shadow_paths_absent": [
        f"{RUNNER.SDK_DIRECTORY_TEXT}/{name}" for name in RUNNER.SDK_SHADOW_NAMES
    ],
    "singularity_path_resolution": RUNNER.SINGULARITY_PATH_TEXT,
    "sole_sdk_sif": RUNNER.SIF_PATH_TEXT,
}


class _Monitor:
    def __init__(self, *, anomalous: bool = False) -> None:
        self.anomalous = anomalous
        self.started = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> dict[str, object]:
        observed = {
            "argv": list(RUNNER.SDK_DEBUG_SHELL_COMPILE_ARGV),
            "executable": RUNNER.SDK_DEBUG_SHELL_PATH_TEXT,
            "pid": 501,
            "ppid": 500,
        }
        return {
            "anomalies": ([{"synthetic": True}] if self.anomalous else []),
            "complete": self.started,
            "interval_milliseconds": 50,
            "observed_relevant_processes": [observed],
            "sample_count": 2,
        }


def _output(*, root: str, marker: int = 0, exists: bool = True) -> dict[str, object]:
    core = {
        "directories": [],
        "files": (
            [
                {
                    "mode_octal": "0600",
                    "path": "artifact.bin",
                    "sha256": f"{marker:x}".rjust(64, "0"),
                    "size_bytes": 1,
                }
            ]
            if exists
            else []
        ),
    }
    return {
        **core,
        "entry_count": 1 if exists else 0,
        "exists": exists,
        "root": (
            {
                "device": 1,
                "inode": 3,
                "mode_octal": "0700",
                "path": root,
                "uid": 1000,
            }
            if exists
            else None
        ),
        "total_bytes": 1 if exists else 0,
        "tree_sha256": RUNNER._sha(RUNNER._canonical(core)),
    }


def _hooks(
    state: dict[str, object],
    *,
    compile_exit: int = 0,
    version_ok: bool = True,
    output_race: bool = False,
    unexpected: bool = False,
    monitor_anomaly: bool = False,
) -> object:
    released = state

    def acquire(_path: Path) -> object:
        return RUNNER.HeldLock(
            7,
            {
                "acquired": True,
                "mode_octal": "0600",
                "path": RUNNER.SHARED_LOCK_PATH_TEXT,
                "shared_across_campaigns": True,
            },
            lambda: released.__setitem__("released", True),
        )

    def process(
        argv: tuple[str, ...],
        _cwd: Path,
        _timeout: int,
        _maximum: int,
        _environment: dict[str, str],
    ) -> object:
        state.setdefault("argv", []).append(argv)
        if len(state["argv"]) == 1:
            return _process(
                exit_status=0 if version_ok else 1,
                stdout=RUNNER.EXPECTED_VERSION_STDOUT if version_ok else b"",
                stderr=b"" if version_ok else b"version rejected\n",
            )
        return _process(exit_status=compile_exit, stderr=b"compiler diagnostic\n")

    inventory_count = 0

    def inventory(_work: object) -> dict[str, object]:
        nonlocal inventory_count
        inventory_count += 1
        return _output(
            root=f"{_work.protocol_path}/out",
            marker=inventory_count if output_race else 0,
        )

    census_calls = 0

    def census() -> list[dict[str, object]]:
        nonlocal census_calls
        census_calls += 1
        return [
            {
                "argv": ["python", "runner.py"],
                "executable": "/usr/bin/python",
                "pid": 100 + census_calls,
                "ppid": 1,
            }
        ]

    def load_plan() -> tuple[dict[str, object], dict[str, object]]:
        plan = json.loads(RUNNER.PLAN_PATH.read_bytes())
        plan["campaign_root"] = RUNNER.GENERIC_CAMPAIGN_ROOT_TEXT
        plan["shared_lock_path"] = RUNNER.SHARED_LOCK_PATH_TEXT
        plan["environment"] = copy.deepcopy(RUNNER.ENVIRONMENT_POLICY)
        plan["launcher_custody"] = copy.deepcopy(RUNNER.LAUNCHER_CUSTODY_POLICY)
        return plan, {
            **_identity("plan", RUNNER._sha(RUNNER._canonical(plan) + b"\n")),
            "size_bytes": len(RUNNER._canonical(plan) + b"\n"),
        }

    return RUNNER.Hooks(
        platform_ok=lambda: True,
        create_attempt=RUNNER._create_attempt_at_root,
        acquire_lock=acquire,
        census=census,
        unexpected=lambda _rows: [{"synthetic": True}] if unexpected else [],
        monitor_factory=lambda: _Monitor(anomalous=monitor_anomaly),
        forbidden_environment=lambda: ([], []),
        load_plan=load_plan,
        source_snapshot=lambda: copy.deepcopy(SOURCE_ROWS),
        control_snapshot=lambda: copy.deepcopy(CONTROL_ROWS),
        launcher_snapshot=lambda: copy.deepcopy(LAUNCHER_SNAPSHOT),
        prepare_workspace=RUNNER._prepare_workspace,
        process_runner=process,
        output_inventory=inventory,
        host=lambda: {
            "architecture": "x86_64",
            "hostname": "synthetic",
            "os_name": "Synthetic",
            "python": "CPython 3.13.0",
            "uid": 1000,
        },
    )


def _install_custody(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        RUNNER,
        "_repository_controls_snapshot",
        lambda: copy.deepcopy(REPOSITORY_ROWS),
    )
    monkeypatch.setattr(
        RUNNER,
        "_git_custody",
        lambda **_kwargs: {
            "commit": "1" * 40,
            "detached_head": True,
            "exact_head_tags": [RUNNER.COMPAT_SOURCE_TAG],
            "message_field_order": list(RUNNER.TAG_FIELD_ORDER),
            "message_fields": {},
            "message_narrative": RUNNER.TAG_NARRATIVE,
            "origin": RUNNER.EXPECTED_ORIGIN,
            "read_only_git_probe_count": 10,
            "tag": RUNNER.COMPAT_SOURCE_TAG,
            "tag_object": "2" * 40,
            "tagger_identity": RUNNER.TAGGER_IDENTITY,
            "tree": "3" * 40,
            "worktree_clean": True,
        },
    )


def _receipt(result: object) -> dict[str, object]:
    raw = result.receipt_path.read_bytes()
    assert raw == RUNNER._canonical(json.loads(raw)) + b"\n"
    sidecar = result.receipt_path.with_name(RUNNER.SIDECAR_NAME).read_bytes()
    assert sidecar == (
        f"{hashlib.sha256(raw).hexdigest()}  {RUNNER.RECEIPT_NAME}\n".encode("ascii")
    )
    return json.loads(raw)


def test_sources_are_exact_lf_only_independent_one_by_one_memcpy() -> None:
    layout = (RUNNER.SOURCE_ROOT / "layout.csl").read_bytes()
    pe = (RUNNER.SOURCE_ROOT / "pe_program.csl").read_bytes()
    for name, raw in (("layout.csl", layout), ("pe_program.csl", pe)):
        assert b"\r" not in raw
        assert not raw.startswith(b"\xef\xbb\xbf")
        raw.decode("ascii")
        assert raw.endswith(b"\n")
        assert (
            hashlib.sha256(raw).hexdigest()
            == (RUNNER.SOURCE_IDENTITIES[name]["sha256"])
        )
        assert len(raw) == RUNNER.SOURCE_IDENTITIES[name]["size_bytes"]
    layout_text = layout.decode("ascii")
    pe_text = pe.decode("ascii")
    assert "const width: i16 = 1;" in layout_text
    assert "const height: i16 = 1;" in layout_text
    assert layout_text.count('@import_module("<memcpy/get_params>"') == 1
    assert '@set_tile_code(0, 0, "pe_program.csl"' in layout_text
    assert '@export_name("compat_value", [*]u32, false);' in layout_text
    assert pe_text.count('@import_module("<memcpy/memcpy>"') == 1
    assert pe_text.count("const action_direction: u32 = 7;") == 1
    assert pe_text.count("compat_value[0] = action_direction;") == 1
    assert "const compat_value_ptr: [*]u32" in pe_text
    combined = layout_text + pe_text
    for forbidden in (
        "third_party",
        "cerebras_allreduce",
        "reduce_params",
        "descriptor",
        "../",
    ):
        assert forbidden not in combined


def test_plan_is_canonical_ascii_lf_and_closed() -> None:
    raw = RUNNER.PLAN_PATH.read_bytes()
    assert b"\r" not in raw
    assert not raw.startswith(b"\xef\xbb\xbf")
    raw.decode("ascii")
    plan = json.loads(raw)
    assert raw == RUNNER._canonical(plan) + b"\n"
    RUNNER._validate_plan_closed(plan)
    assert plan["authority"] == RUNNER.AUTHORITY
    assert len(plan["authority"]) == 14
    assert not any(plan["authority"].values())
    assert plan["compile_argv"] == list(RUNNER.COMPILE_ARGV)
    assert plan["compile_command"] == RUNNER.DOCUMENTED_COMMAND
    assert list(RUNNER.COMPILE_ARGV) == [
        "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc",
        "./layout.csl",
        "--arch=wse3",
        "--fabric-dims=8,3",
        "--fabric-offsets=4,1",
        "-o",
        "out",
        "--memcpy",
        "--channels=1",
    ]
    assert RUNNER.DOCUMENTED_COMMAND == " ".join(RUNNER.COMPILE_ARGV)
    assert plan["source_files"] == RUNNER.SOURCE_IDENTITIES
    assert plan["git_custody"]["message_field_order"] == list(RUNNER.TAG_FIELD_ORDER)
    assert plan["launch_counts"] == {"runtime": 0, "simulator": 0, "wse": 0}
    assert not any(
        key in plan["git_custody"] for key in ("commit", "tree", "tag_object")
    )


@pytest.mark.parametrize(
    "mutation",
    ("top-extra", "claim-extra", "tag-order", "limit", "source-extra"),
)
def test_plan_closed_schema_rejects_adversarial_mutation(mutation: str) -> None:
    plan = json.loads(RUNNER.PLAN_PATH.read_bytes())
    if mutation == "top-extra":
        plan["ignored"] = True
    elif mutation == "claim-extra":
        plan["claim_policy"]["ignored"] = True
    elif mutation == "tag-order":
        plan["git_custody"]["message_field_order"][0:2] = reversed(
            plan["git_custody"]["message_field_order"][0:2]
        )
    elif mutation == "limit":
        plan["limits"]["compile_timeout_seconds"] = 61
    else:
        plan["source_files"]["target.csl"] = {"sha256": "0" * 64, "size_bytes": 1}
    with pytest.raises(RUNNER.ProbeError):
        RUNNER._validate_plan_closed(plan)


def test_success_retains_canonical_nonadvancing_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    state: dict[str, object] = {}
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(state),
    )
    receipt = _receipt(result)
    assert result.exit_status == 0
    assert receipt["outcome"]["status"] == "generic-toolchain-syntax-compatible"
    assert receipt["outcome"]["compatibility_established"] is True
    assert receipt["outcome"]["advances_to_d0r1_target_compile"] is False
    assert receipt["authority"] == RUNNER.AUTHORITY
    assert not any(receipt["authority"].values())
    assert receipt["execution"]["compiler_invocations"] == 1
    assert receipt["execution"]["version_probe_invocations"] == 1
    assert receipt["execution"]["runtime_launches"] == 0
    assert receipt["execution"]["simulator_launches"] == 0
    assert receipt["execution"]["wse_launches"] == 0
    assert receipt["execution"]["compile"]["argv"] == list(RUNNER.COMPILE_ARGV)
    assert receipt["execution"]["version_probe"]["argv"] == list(RUNNER.VERSION_ARGV)
    assert state["argv"] == [RUNNER.VERSION_ARGV, RUNNER.COMPILE_ARGV]
    assert state["released"] is True
    assert receipt["controls"]["unchanged"] is True
    assert receipt["repository_controls"]["unchanged"] is True
    assert receipt["source"]["repository_unchanged"] is True
    assert receipt["source"]["working_copy_unchanged"] is True
    assert receipt["git"]["tag"] == RUNNER.COMPAT_SOURCE_TAG


def test_clean_compiler_rejection_is_retained_without_compatibility(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks({}, compile_exit=1),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["outcome"]["compatibility_established"] is False
    assert receipt["outcome"]["reason_codes"] == ["compiler-rejected-generic-probe"]
    assert receipt["execution"]["compile"]["exit_status"] == 1
    assert receipt["errors"] == []
    assert not any(receipt["authority"].values())


def test_version_failure_prevents_compiler(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    state: dict[str, object] = {}
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(state, version_ok=False),
    )
    receipt = _receipt(result)
    assert state["argv"] == [RUNNER.VERSION_ARGV]
    assert receipt["execution"]["compiler_invocations"] == 0
    assert receipt["outcome"]["reason_codes"] == ["version-probe-failed"]
    assert receipt["outcome"]["compatibility_established"] is False


@pytest.mark.parametrize(
    ("options", "reason"),
    (
        ({"output_race": True}, "output-tree-raced"),
        ({"monitor_anomaly": True}, "process-monitor-anomaly"),
        ({"unexpected": True}, "exclusive-process-present"),
    ),
)
def test_adversarial_conditions_fail_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    options: dict[str, bool],
    reason: str,
) -> None:
    _install_custody(monkeypatch)
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / reason,
        _hooks=_hooks({}, **options),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["outcome"]["compatibility_established"] is False
    assert receipt["outcome"]["reason_codes"] == [reason]
    assert not any(receipt["authority"].values())


def test_attempt_is_irreversibly_consumed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    root = tmp_path / "evidence"
    RUNNER.run_generic_compatibility_probe(
        _evidence_root=root,
        _hooks=_hooks({}),
    )
    with pytest.raises(RUNNER.ProbeError, match="already exists"):
        RUNNER.run_generic_compatibility_probe(
            _evidence_root=root,
            _hooks=_hooks({}),
        )
    claim = root / RUNNER.RUN_NAME / RUNNER.CLAIM_NAME
    assert claim.read_bytes() == RUNNER.CLAIM_BYTES


def _git_case() -> tuple[
    dict[tuple[str, ...], str],
    dict[str, object],
    list[dict[str, object]],
    dict[str, dict[str, object]],
]:
    commit = "1" * 40
    tree = "2" * 40
    tag_object = "3" * 40
    plan_identity = {"sha256": "4" * 64}
    sources = [
        {
            "relative_path": (
                "experiments/016_generic_csl_backend/d0r1_compat_v1/layout.csl"
            ),
            "sha256": RUNNER.SOURCE_IDENTITIES["layout.csl"]["sha256"],
        },
        {
            "relative_path": (
                "experiments/016_generic_csl_backend/d0r1_compat_v1/pe_program.csl"
            ),
            "sha256": RUNNER.SOURCE_IDENTITIES["pe_program.csl"]["sha256"],
        },
    ]
    repositories = copy.deepcopy(REPOSITORY_ROWS)
    message, _ = RUNNER._expected_tag_message(
        commit=commit,
        tree=tree,
        plan_identity=plan_identity,
        source_records=sources,
        repository_controls=repositories,
    )
    raw_tag = (
        f"object {commit}\n"
        "type commit\n"
        f"tag {RUNNER.COMPAT_SOURCE_TAG}\n"
        f"tagger {RUNNER.TAGGER_IDENTITY} 1785370000 +0300\n\n"
        f"{message}"
    )
    mapping = {
        ("rev-parse", "--verify", "HEAD"): commit + "\n",
        ("rev-parse", "HEAD^{tree}"): tree + "\n",
        ("rev-parse", "--abbrev-ref", "HEAD"): "HEAD\n",
        ("status", "--porcelain=v1", "--untracked-files=all"): "",
        ("remote", "get-url", "origin"): RUNNER.EXPECTED_ORIGIN + "\n",
        ("tag", "--points-at", "HEAD"): RUNNER.COMPAT_SOURCE_TAG + "\n",
        ("cat-file", "-t", f"refs/tags/{RUNNER.COMPAT_SOURCE_TAG}"): "tag\n",
        ("rev-parse", f"refs/tags/{RUNNER.COMPAT_SOURCE_TAG}"): tag_object + "\n",
        (
            "rev-parse",
            f"{RUNNER.COMPAT_SOURCE_TAG}^{{commit}}",
        ): commit + "\n",
        ("cat-file", "tag", tag_object): raw_tag,
    }
    return mapping, plan_identity, sources, repositories


def test_git_custody_reconstructs_dynamic_annotated_tag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mapping, plan_identity, sources, repositories = _git_case()
    monkeypatch.setattr(RUNNER, "_git_text", lambda *args: mapping[args])
    custody = RUNNER._git_custody(
        plan_identity=plan_identity,
        source_records=sources,
        repository_controls=repositories,
    )
    assert custody["commit"] == "1" * 40
    assert custody["tree"] == "2" * 40
    assert custody["tag_object"] == "3" * 40
    assert custody["message_field_order"] == list(RUNNER.TAG_FIELD_ORDER)
    assert custody["message_fields"]["runner-sha256"] == "b" * 64
    assert custody["read_only_git_probe_count"] == 10


@pytest.mark.parametrize(
    "mutation", ("attached", "dirty", "extra-tag", "tagger", "message")
)
def test_git_custody_rejects_mutation(
    monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    mapping, plan_identity, sources, repositories = _git_case()
    if mutation == "attached":
        mapping[("rev-parse", "--abbrev-ref", "HEAD")] = "main\n"
    elif mutation == "dirty":
        mapping[("status", "--porcelain=v1", "--untracked-files=all")] = " M x\n"
    elif mutation == "tagger":
        key = ("cat-file", "tag", "3" * 40)
        mapping[key] = mapping[key].replace(
            RUNNER.TAGGER_IDENTITY,
            "Someone Else <else@example.com>",
            1,
        )
    elif mutation == "extra-tag":
        mapping[("tag", "--points-at", "HEAD")] += "other\n"
    else:
        key = ("cat-file", "tag", "3" * 40)
        mapping[key] = mapping[key].replace("layout-sha256:", "unexpected-field:", 1)
    monkeypatch.setattr(RUNNER, "_git_text", lambda *args: mapping[args])
    with pytest.raises(RUNNER.ProbeError):
        RUNNER._git_custody(
            plan_identity=plan_identity,
            source_records=sources,
            repository_controls=repositories,
        )


def test_cli_exposes_no_compiler_or_execution_override() -> None:
    with pytest.raises(SystemExit):
        RUNNER._parse_args(["--cslc", "/tmp/fake"])
    with pytest.raises(SystemExit):
        RUNNER._parse_args(["--run-name", "run-002"])


def test_import_has_no_probe_side_effects() -> None:
    assert isinstance(RUNNER, ModuleType)
    assert not (RUNNER.EVIDENCE_ROOT / RUNNER.RUN_NAME).exists()


def test_negative_compiler_exit_is_incomplete_not_invalid_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    state: dict[str, object] = {}
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "negative-exit",
        _hooks=_hooks(state, compile_exit=-9),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["execution"]["compile"]["exit_status"] == -9
    assert receipt["outcome"]["reason_codes"] == ["compiler-process-incomplete"]
    assert receipt["errors"][0]["step"] == "compiler"
    assert receipt["output"] is None
    assert state["argv"] == [RUNNER.VERSION_ARGV, RUNNER.COMPILE_ARGV]


def test_terminal_validator_has_one_bounded_implementation() -> None:
    source = RUNNER_PATH.read_text(encoding="utf-8")
    assert source.count("def _validate_terminal_receipt_for_write(") == 1
    assert "_validate_terminal_receipt_for_write_legacy" not in source
    assert 'receipt["exclusivity"].get(' not in source


def test_terminal_validator_rejects_cross_field_mutations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "validator-mutations",
        _hooks=_hooks({}),
    )
    original = _receipt(result)
    mutations: list[dict[str, object]] = []

    mutated = copy.deepcopy(original)
    mutated["exclusivity"] = []
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["claim"]["sha256"] = "0" * 64
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["execution"]["runtime_launches"] = 1
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["execution"]["compile"]["cwd"] += "\\shadow"
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["controls"]["after"][0]["sha256"] = "0" * 64
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["output"]["total_bytes"] += 1
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["outcome"]["compatibility_established"] = False
    mutations.append(mutated)

    for receipt in mutations:
        with pytest.raises(
            RUNNER.ProbeError,
            match="terminal",
        ) as captured:
            RUNNER._validate_terminal_receipt_for_write(
                receipt,
                status="generic-toolchain-syntax-compatible",
                exit_status=0,
            )
        assert captured.value.code == "terminal-receipt-invalid"


def test_full_validator_fault_uses_independent_clock_free_emergency_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)

    def fail_validator(*_args: object, **_kwargs: object) -> None:
        raise RUNNER.ProbeError(
            "synthetic-validator-fault",
            "terminal",
            "synthetic validator fault",
        )

    monkeypatch.setattr(
        RUNNER,
        "_validate_terminal_receipt_for_write",
        fail_validator,
    )
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "validator-fault",
        _hooks=_hooks({}),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["recorded_at_utc"] is None
    assert receipt["outcome"]["compatibility_established"] is False
    assert receipt["outcome"]["reason_codes"] == ["terminal-assembly-failed"]
    assert receipt["errors"][0]["step"] == "terminal"
    assert receipt["claim"]["sha256"] == hashlib.sha256(RUNNER.CLAIM_BYTES).hexdigest()


def test_preclaim_publication_fault_rolls_back_exact_new_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "preclaim-rollback"

    def fail_publication(*_args: object, **_kwargs: object) -> object:
        raise OSError("synthetic preclaim publication fault")

    target = (
        "_commit_attempt_claim_at"
        if os.name == "posix"
        else "_commit_attempt_claim_path"
    )
    monkeypatch.setattr(RUNNER, target, fail_publication)
    with pytest.raises(OSError, match="synthetic preclaim publication fault"):
        RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    assert not (root / RUNNER.RUN_NAME).exists()


def test_existing_unclaimed_run_is_explicit_preclaim_residue(
    tmp_path: Path,
) -> None:
    root = tmp_path / "preclaim-residue"
    root.mkdir(mode=0o700)
    (root / RUNNER.RUN_NAME).mkdir(mode=0o700)
    with pytest.raises(RUNNER.ProbeError) as captured:
        RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    assert captured.value.code == "attempt-preclaim-residue"


@pytest.mark.skipif(
    os.name != "posix",
    reason="descriptor-relative rename custody is POSIX-only",
)
def test_attempt_run_rename_and_substitution_is_rejected(
    tmp_path: Path,
) -> None:
    root = tmp_path / "run-rename"
    attempt = RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    renamed = root / "run-renamed"
    try:
        (root / RUNNER.RUN_NAME).rename(renamed)
        (root / RUNNER.RUN_NAME).mkdir(mode=0o700)
        with pytest.raises(RUNNER.ProbeError) as captured:
            RUNNER._validate_attempt_custody(attempt)
        assert captured.value.code == "attempt-directory-raced"
    finally:
        attempt.close()


@pytest.mark.skipif(
    os.name != "posix",
    reason="descriptor-relative rename custody is POSIX-only",
)
def test_attempt_root_rename_and_substitution_is_rejected(
    tmp_path: Path,
) -> None:
    root = tmp_path / "root-rename"
    attempt = RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    renamed = tmp_path / "root-renamed"
    try:
        root.rename(renamed)
        root.mkdir(mode=0o700)
        with pytest.raises(RUNNER.ProbeError) as captured:
            RUNNER._validate_attempt_custody(attempt)
        assert captured.value.code == "attempt-directory-raced"
    finally:
        attempt.close()


def test_receipt_publish_postcommit_fault_never_overwrites(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    hooks = _hooks({})
    original_create = hooks.create_attempt

    def create_and_arm(root: Path, run_name: str) -> object:
        attempt = original_create(root, run_name)
        if os.name == "posix":
            original_publish = RUNNER._publish_exclusive_at

            def publish_then_fault(
                descriptor: int,
                name: str,
                display: str,
                payload: bytes,
            ) -> object:
                result = original_publish(descriptor, name, display, payload)
                if name == RUNNER.RECEIPT_NAME:
                    raise OSError("synthetic postcommit receipt fault")
                return result

        else:
            original_publish = RUNNER._publish_exclusive_path

            def publish_then_fault(path: Path, payload: bytes) -> object:
                result = original_publish(path, payload)
                if path.name == RUNNER.RECEIPT_NAME:
                    raise OSError("synthetic postcommit receipt fault")
                return result

        monkeypatch.setattr(
            RUNNER,
            (
                "_publish_exclusive_at"
                if os.name == "posix"
                else "_publish_exclusive_path"
            ),
            publish_then_fault,
        )
        return attempt

    hooks.create_attempt = create_and_arm
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "postcommit",
        _hooks=hooks,
    )
    raw = result.receipt_path.read_bytes()
    receipt = json.loads(raw)
    assert result.status == "terminal-publication-failed"
    assert result.exit_status == 1
    assert receipt["outcome"]["status"] == "generic-toolchain-syntax-compatible"
    assert not result.receipt_path.with_name(RUNNER.SIDECAR_NAME).exists()
    assert list(result.run_root.glob(f"{RUNNER.RECEIPT_NAME}*")) == [
        result.receipt_path
    ]


def test_staged_claim_fault_leaves_no_claim_and_attempt_is_unconsumed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "staged-claim-fault"
    if os.name == "posix":
        original_write = RUNNER._write_exclusive_at

        def write_then_fault(
            descriptor: int,
            name: str,
            display: str,
            payload: bytes,
            *,
            mode: int = 0o600,
        ) -> object:
            original_write(
                descriptor,
                name,
                display,
                payload,
                mode=mode,
            )
            raise OSError("synthetic staged claim fsync fault")

        target = "_write_exclusive_at"
    else:
        original_write = RUNNER._write_exclusive

        def write_then_fault(
            path: Path,
            payload: bytes,
            *,
            mode: int = 0o600,
        ) -> object:
            original_write(path, payload, mode=mode)
            raise OSError("synthetic staged claim fsync fault")

        target = "_write_exclusive"

    monkeypatch.setattr(RUNNER, target, write_then_fault)
    with pytest.raises(OSError, match="staged claim"):
        RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    assert not (root / RUNNER.RUN_NAME / RUNNER.CLAIM_NAME).exists()
    assert not (root / RUNNER.RUN_NAME).exists()

    monkeypatch.setattr(RUNNER, target, original_write)
    attempt = RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    try:
        assert (root / RUNNER.RUN_NAME / RUNNER.CLAIM_NAME).read_bytes() == (
            RUNNER.CLAIM_BYTES
        )
    finally:
        attempt.close()


def test_sidecar_publication_failure_has_no_promotable_pair_or_overwrite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    hooks = _hooks({})
    original_create = hooks.create_attempt

    def create_and_arm(root: Path, run_name: str) -> object:
        attempt = original_create(root, run_name)
        if os.name == "posix":
            original_publish = RUNNER._publish_exclusive_at

            def fail_sidecar(
                descriptor: int,
                name: str,
                display: str,
                payload: bytes,
            ) -> object:
                if name == RUNNER.SIDECAR_NAME:
                    raise OSError("synthetic sidecar fault")
                return original_publish(descriptor, name, display, payload)

        else:
            original_publish = RUNNER._publish_exclusive_path

            def fail_sidecar(path: Path, payload: bytes) -> object:
                if path.name == RUNNER.SIDECAR_NAME:
                    raise OSError("synthetic sidecar fault")
                return original_publish(path, payload)

        monkeypatch.setattr(
            RUNNER,
            (
                "_publish_exclusive_at"
                if os.name == "posix"
                else "_publish_exclusive_path"
            ),
            fail_sidecar,
        )
        return attempt

    hooks.create_attempt = create_and_arm
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "sidecar-fault",
        _hooks=hooks,
    )
    assert result.status == "terminal-publication-failed"
    assert result.exit_status == 1
    assert result.receipt_path.exists()
    assert not result.receipt_path.with_name(RUNNER.SIDECAR_NAME).exists()
    assert not result.run_root.joinpath(f".{RUNNER.SIDECAR_NAME}.pending").exists()
    assert len(list(result.run_root.glob(RUNNER.RECEIPT_NAME))) == 1


def test_descriptor_close_fault_preserves_committed_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    original_close = RUNNER.Attempt.close

    def close_then_fault(attempt: object) -> None:
        original_close(attempt)
        raise OSError("synthetic descriptor close fault")

    monkeypatch.setattr(RUNNER.Attempt, "close", close_then_fault)
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "close-fault",
        _hooks=_hooks({}),
    )
    receipt = _receipt(result)
    assert result.exit_status == 0
    assert receipt["outcome"]["status"] == "generic-toolchain-syntax-compatible"
    assert RUNNER._result_pair_is_exact(result) is True


@pytest.mark.skipif(
    os.name != "posix",
    reason="mode/uid descriptor custody is POSIX-only",
)
def test_attempt_root_mode_and_run_uid_mutations_are_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "mode-uid-mutation"
    attempt = RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    try:
        root.chmod(0o755)
        with pytest.raises(RUNNER.ProbeError) as mode_error:
            RUNNER._validate_attempt_custody(attempt)
        assert mode_error.value.code == "attempt-directory-raced"
        root.chmod(0o700)

        original_fstat = RUNNER.os.fstat

        def altered_fstat(descriptor: int) -> object:
            observed = original_fstat(descriptor)
            if descriptor != attempt.descriptor:
                return observed
            return SimpleNamespace(
                st_dev=observed.st_dev,
                st_ino=observed.st_ino,
                st_mode=observed.st_mode,
                st_uid=observed.st_uid + 1,
            )

        monkeypatch.setattr(RUNNER.os, "fstat", altered_fstat)
        with pytest.raises(RUNNER.ProbeError) as uid_error:
            RUNNER._validate_attempt_custody(attempt)
        assert uid_error.value.code == "attempt-directory-raced"
    finally:
        root.chmod(0o700)
        attempt.close()


def test_serialized_protocol_evidence_contains_no_backslash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "protocol-paths",
        _hooks=_hooks({}),
    )
    raw = result.receipt_path.read_bytes()
    receipt = json.loads(raw)
    protocol_strings: list[str] = []

    def collect(value: object, key: str = "") -> None:
        if isinstance(value, dict):
            for child_key, child in value.items():
                collect(child, child_key)
        elif isinstance(value, list):
            for child in value:
                collect(child, key)
        elif isinstance(value, str) and (
            key in {"campaign_root", "cwd", "path", "resolved_path"}
            or key.endswith("argv")
        ):
            protocol_strings.append(value)

    collect(receipt)
    protocol_strings.extend(receipt["environment"]["literal"].values())
    assert protocol_strings
    assert all("\\" not in value for value in protocol_strings)
    assert all("\\" not in argument for argument in RUNNER.VERSION_ARGV)
    assert all("\\" not in argument for argument in RUNNER.COMPILE_ARGV)
    assert all(
        "\\" not in value
        for value in RUNNER._expected_compiler_environment(
            Path("/protocol/run-001")
        ).values()
    )
    assert result.exit_status == 0


def test_absent_output_is_valid_nonadvancing_failure_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    hooks = _hooks({})
    hooks.output_inventory = lambda workspace: _output(
        root=f"{workspace.protocol_path}/out",
        exists=False,
    )
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "absent-output",
        _hooks=hooks,
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["outcome"]["reason_codes"] == ["compiled-output-invalid"]
    assert receipt["outcome"]["compatibility_established"] is False
    assert receipt["output"]["exists"] is False


def _arm_claim_postlink_fault(monkeypatch: pytest.MonkeyPatch) -> None:
    original_link = RUNNER.os.link

    def link_then_fault(
        source: object,
        destination: object,
        *args: object,
        **kwargs: object,
    ) -> None:
        original_link(source, destination, *args, **kwargs)
        if Path(destination).name == RUNNER.CLAIM_NAME:
            raise OSError("synthetic postlink claim publication fault")

    monkeypatch.setattr(RUNNER.os, "link", link_then_fault)


def test_claim_postlink_fault_returns_exact_terminal_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    _arm_claim_postlink_fault(monkeypatch)
    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "claim-postlink",
        _hooks=_hooks({}),
    )
    receipt = _receipt(result)
    claim_path = result.run_root / RUNNER.CLAIM_NAME
    assert claim_path.read_bytes() == RUNNER.CLAIM_BYTES
    assert receipt["claim"]["sha256"] == hashlib.sha256(RUNNER.CLAIM_BYTES).hexdigest()
    assert receipt["outcome"]["compatibility_established"] is False
    assert receipt["outcome"]["reason_codes"] == ["attempt-claim-postcommit-failed"]
    assert receipt["errors"][0]["step"] == "attempt"
    assert result.exit_status == 1
    assert RUNNER._result_pair_is_exact(result) is True


def test_persistent_final_claim_identity_fault_is_not_reused_after_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    _arm_claim_postlink_fault(monkeypatch)
    final_identity_calls = 0
    if os.name == "posix":
        original_identity = RUNNER._file_identity_at

        def reject_final_claim_identity(
            descriptor: int,
            name: str,
            display: str,
            **kwargs: object,
        ) -> object:
            nonlocal final_identity_calls
            if name == RUNNER.CLAIM_NAME:
                final_identity_calls += 1
                raise RUNNER.ProbeError(
                    "synthetic-persistent-claim-identity-fault",
                    "identity",
                    "synthetic persistent final claim identity fault",
                )
            return original_identity(
                descriptor,
                name,
                display,
                **kwargs,
            )

        monkeypatch.setattr(
            RUNNER,
            "_file_identity_at",
            reject_final_claim_identity,
        )
    else:
        original_identity = RUNNER._file_identity

        def reject_final_claim_identity(
            path: Path,
            **kwargs: object,
        ) -> object:
            nonlocal final_identity_calls
            if path.name == RUNNER.CLAIM_NAME:
                final_identity_calls += 1
                raise RUNNER.ProbeError(
                    "synthetic-persistent-claim-identity-fault",
                    "identity",
                    "synthetic persistent final claim identity fault",
                )
            return original_identity(path, **kwargs)

        monkeypatch.setattr(
            RUNNER,
            "_file_identity",
            reject_final_claim_identity,
        )

    result = RUNNER.run_generic_compatibility_probe(
        _evidence_root=tmp_path / "persistent-claim-identity",
        _hooks=_hooks({}),
    )
    receipt = _receipt(result)
    assert final_identity_calls == 0
    assert (result.run_root / RUNNER.CLAIM_NAME).read_bytes() == (RUNNER.CLAIM_BYTES)
    assert receipt["claim"]["sha256"] == hashlib.sha256(RUNNER.CLAIM_BYTES).hexdigest()
    assert receipt["outcome"]["reason_codes"] == ["attempt-claim-postcommit-failed"]
    assert receipt["outcome"]["compatibility_established"] is False
    assert result.exit_status == 1
    assert RUNNER._result_pair_is_exact(result) is True
