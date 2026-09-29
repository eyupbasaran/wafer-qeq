from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import PurePosixPath

import pytest

from waferqeq_compiler.a2_activation import (
    REQUIRED_BINDING_NAMES,
    ActivationBinding,
    ActivationClosure,
    SyntheticActivationValidation,
)
from waferqeq_compiler.a2_budget import (
    BudgetCaps,
    BudgetEvent,
    BudgetLedger,
    BudgetSnapshot,
    budget_event_sha256,
)
from waferqeq_compiler.a2_linux_runner import (
    A2LinuxRunnerError,
    CgroupNodeIdentity,
    FROZEN_THREAD_ENVIRONMENT,
    LinuxCgroupRunner,
    LinuxIsolationManifest,
    PreExecBootstrapRequest,
    PreExecWorkerIdentity,
    RunnerLifecycleLedger,
    TRUSTED_BOOTSTRAP_MECHANISMS,
    WorkerControlSnapshot,
    WorkerTerminationReport,
    exact_budget_profile_sha256,
    format_id_set,
    isolation_manifest_sha256,
    lifecycle_event_sha256,
    lifecycle_ledger_sha256,
    parse_cpu_stat_usage_ns,
    parse_id_set,
    parse_memory_events_local,
    parse_memory_peak_bytes,
    pre_exec_bootstrap_request_sha256,
    pre_exec_worker_identity_sha256,
    runner_evidence_bindings_sha256,
)


ROOT = "/sys/fs/cgroup"
PARENT = "/sys/fs/cgroup/waferqeq-a2"


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _caps(**updates: object) -> BudgetCaps:
    values: dict[str, object] = {
        "profile_id": "synthetic-linux-budget",
        "core_time_ns": 100_000_000,
        "wall_time_ns": 100_000_000,
        "peak_RSS_bytes": 1_000_000,
        "verifier_calls": 2,
        "tree_candidates": 2,
        "complete_schedule_candidates": 2,
        "solver_queries": 2,
        "persistent_state_bytes": 1_000,
    }
    values.update(updates)
    return BudgetCaps(**values)


def _manifest(**updates: object) -> LinuxIsolationManifest:
    values: dict[str, object] = {
        "manifest_id": "synthetic-linux-isolation",
        "cgroup_root": ROOT,
        "delegated_parent": PARENT,
        "cpu_ids": (2, 3),
        "host_manifest_sha256": _digest("host"),
        "frequency_policy_manifest_sha256": _digest("frequency"),
        "network_policy_manifest_sha256": _digest("network"),
    }
    values.update(updates)
    return LinuxIsolationManifest(**values)


def _activation(
    manifest: LinuxIsolationManifest,
    *,
    numeric: str,
    source: str,
    run_spec: str,
) -> tuple[SyntheticActivationValidation, dict[str, str]]:
    bindings = {name: _digest(name) for name in REQUIRED_BINDING_NAMES}
    bindings["host-environment-isolation-manifest"] = isolation_manifest_sha256(
        manifest
    )
    bindings["numeric-budget-profiles"] = numeric
    bindings["budget-harness-source"] = source
    authorization = SyntheticActivationValidation(
        cohort="validation",
        protocol_sha256=run_spec,
        activation_closure_sha256=_digest("synthetic-activation-closure"),
        resolved_bindings=tuple(
            ActivationBinding(name=name, sha256=bindings[name])
            for name in REQUIRED_BINDING_NAMES
        ),
    )
    return authorization, bindings


class FakeCgroupFileSystem:
    def __init__(self, *, controller_uid: int = 0) -> None:
        self.root = PurePosixPath(ROOT)
        self.parent = PurePosixPath(PARENT)
        self.controller_uid = controller_uid
        self.directories: set[PurePosixPath] = set()
        self.files: dict[PurePosixPath, str] = {}
        self.identities: dict[PurePosixPath, CgroupNodeIdentity] = {}
        self.symlinks: set[PurePosixPath] = set()
        self.writes: list[tuple[PurePosixPath, str]] = []
        self.calls = 0
        self.next_inode = 10
        self.cpu_reads = 0
        self.mutate_on_cpu_read: int | None = None
        self.mutation: object | None = None
        self._add_ancestors(self.parent)
        self._add_file(self.root / "cgroup.controllers", "cpu cpuset memory pids\n")
        self._add_file(self.root / "cgroup.type", "domain\n")
        self._add_file(
            self.parent / "cgroup.controllers", "cpu cpuset memory pids\n"
        )
        self._add_file(self.parent / "cgroup.subtree_control", "cpu cpuset memory pids\n")
        self._add_file(self.parent / "cgroup.type", "domain\n")
        self._add_file(self.parent / "cgroup.events", "populated 0\nfrozen 0\n")
        self._add_file(self.parent / "cgroup.procs", "")
        self._add_file(self.parent / "cpuset.cpus.effective", "0-3\n")
        self._add_file(self.parent / "cpuset.mems.effective", "0\n")
        self._add_file(self.parent / "cgroup.kill", "")

    def _identity(self, kind: str, *, owner_uid: int | None = None) -> CgroupNodeIdentity:
        identity = CgroupNodeIdentity(
            device=1,
            inode=self.next_inode,
            kind=kind,
            owner_uid=self.controller_uid if owner_uid is None else owner_uid,
            owner_gid=0,
            mode=0o755 if kind == "directory" else 0o644,
        )
        self.next_inode += 1
        return identity

    def _add_ancestors(self, path: PurePosixPath) -> None:
        current = PurePosixPath("/")
        for part in ("", *path.parts[1:]):
            if part:
                current /= part
            if current not in self.directories:
                self.directories.add(current)
                self.identities[current] = self._identity("directory", owner_uid=0)

    def _add_file(self, path: PurePosixPath, value: str) -> None:
        self.files[path] = value
        self.identities[path] = self._identity("regular", owner_uid=0)

    def mount_type(self, path: PurePosixPath) -> str | None:
        self.calls += 1
        return "cgroup2" if path == self.root else None

    def lstat_kind(self, path: PurePosixPath) -> str:
        self.calls += 1
        if path in self.symlinks:
            return "symlink"
        if path in self.directories:
            return "directory"
        if path in self.files:
            return "regular"
        return "missing"

    def read_text(self, path: PurePosixPath) -> str:
        self.calls += 1
        if path.name == "cpu.stat":
            self.cpu_reads += 1
            if self.mutate_on_cpu_read == self.cpu_reads:
                assert callable(self.mutation)
                self.mutation()
        return self.files[path]

    def write_text(self, path: PurePosixPath, value: str) -> None:
        self.calls += 1
        self.writes.append((path, value))
        self.files[path] = value
        directory = path.parent
        if path.name == "cpuset.cpus":
            self.files[directory / "cpuset.cpus.effective"] = value
        elif path.name == "cpuset.mems":
            self.files[directory / "cpuset.mems.effective"] = value
        elif path.name == "cgroup.kill":
            self.set_membership(directory, None)

    def mkdir(self, path: PurePosixPath) -> None:
        self.calls += 1
        self.directories.add(path)
        self.identities[path] = self._identity("directory")
        defaults = {
            "cgroup.events": "populated 0\nfrozen 0\n",
            "cgroup.kill": "",
            "cgroup.procs": "",
            "cgroup.threads": "",
            "cgroup.type": "domain\n",
            "cpu.stat": "usage_usec 0\nuser_usec 0\nsystem_usec 0\n",
            "cpuset.cpus": "\n",
            "cpuset.cpus.effective": "\n",
            "cpuset.mems": "\n",
            "cpuset.mems.effective": "\n",
            "memory.events.local": "max 0\noom 0\noom_kill 0\n",
            "memory.max": "max\n",
            "memory.oom.group": "0\n",
            "memory.peak": "0\n",
            "pids.current": "0\n",
            "pids.events": "max 0\n",
            "pids.max": "max\n",
            "pids.peak": "0\n",
        }
        for name, value in defaults.items():
            self.files[path / name] = value
            self.identities[path / name] = self._identity("regular")

    def rmdir(self, path: PurePosixPath) -> None:
        self.calls += 1
        for item in tuple(self.files):
            if item.parent == path:
                self.files.pop(item)
                self.identities.pop(item)
        self.directories.remove(path)
        self.identities.pop(path)

    def child_directories(self, path: PurePosixPath) -> tuple[str, ...]:
        self.calls += 1
        return tuple(sorted(item.name for item in self.directories if item.parent == path))

    def node_identity(self, path: PurePosixPath) -> CgroupNodeIdentity:
        self.calls += 1
        return self.identities[path]

    def set_membership(self, path: PurePosixPath, pid: int | None) -> None:
        populated = pid is not None
        self.files[path / "cgroup.events"] = (
            f"populated {int(populated)}\nfrozen 0\n"
        )
        membership = "" if pid is None else f"{pid}\n"
        self.files[path / "cgroup.procs"] = membership
        self.files[path / "cgroup.threads"] = membership
        self.files[path / "pids.current"] = f"{int(populated)}\n"
        if populated:
            self.files[path / "pids.peak"] = "1\n"
        self.files[self.parent / "cgroup.events"] = (
            f"populated {int(populated)}\nfrozen 0\n"
        )

    def set_totals(self, path: PurePosixPath, *, usage_usec: int, memory: int) -> None:
        self.files[path / "cpu.stat"] = (
            f"usage_usec {usage_usec}\nuser_usec {usage_usec}\nsystem_usec 0\n"
        )
        self.files[path / "memory.peak"] = f"{memory}\n"


class FakeClock:
    def __init__(self) -> None:
        self.now_ns = 1_000
        self.overshoot_ns = 0
        self.sleeps: list[int] = []

    def monotonic_ns(self) -> int:
        return self.now_ns

    def sleep_ns(self, duration_ns: int) -> None:
        self.sleeps.append(duration_ns)
        self.now_ns += duration_ns + self.overshoot_ns


class FakeBootstrap:
    def __init__(self, fs: FakeCgroupFileSystem) -> None:
        self.fs = fs
        self.request: PreExecBootstrapRequest | None = None
        self.identity: PreExecWorkerIdentity | None = None
        self.phase = "pre-exec"
        self.report: WorkerTerminationReport | None = None
        self.capabilities: tuple[str, ...] = ()
        self.descendants: tuple[int, ...] = ()
        self.cgroupfs_mount = False
        self.control_fds = 0
        self.may_write = False
        self.kill_calls = 0
        self.bootstrap_usage_usec = 0
        self.bootstrap_memory = 0

    def create_pre_exec_worker(
        self, request: PreExecBootstrapRequest
    ) -> PreExecWorkerIdentity:
        self.request = request
        self.identity = PreExecWorkerIdentity(
            pid=321,
            pidfd_identity_sha256=_digest("pidfd-321"),
            process_identity_sha256=_digest("process-321-starttime-77"),
            process_starttime_ticks=77,
            thread_group_id=321,
            thread_ids=(321,),
            mechanism="clone3-clone-into-cgroup-pidfd",
            bootstrap_request_sha256=pre_exec_bootstrap_request_sha256(request),
            cgroup_path=request.attempt_cgroup_path,
            created_in_leaf=True,
            pre_exec_gate=True,
        )
        path = PurePosixPath(request.attempt_cgroup_path)
        self.fs.set_membership(path, 321)
        self.fs.set_totals(
            path,
            usage_usec=self.bootstrap_usage_usec,
            memory=self.bootstrap_memory,
        )
        return self.identity

    def inspect_worker(
        self, identity: PreExecWorkerIdentity
    ) -> WorkerControlSnapshot:
        assert self.request is not None and identity == self.identity
        return WorkerControlSnapshot(
            worker_identity_sha256=pre_exec_worker_identity_sha256(identity),
            pid=identity.pid,
            pidfd_identity_sha256=identity.pidfd_identity_sha256,
            process_identity_sha256=identity.process_identity_sha256,
            process_starttime_ticks=identity.process_starttime_ticks,
            thread_group_id=identity.thread_group_id,
            thread_ids=identity.thread_ids,
            cgroup_path=identity.cgroup_path,
            descendant_process_ids=self.descendants,
            cpu_affinity=self.request.cpu_affinity,
            thread_environment=FROZEN_THREAD_ENVIRONMENT,
            network_policy_manifest_sha256=(
                self.request.network_policy_manifest_sha256
            ),
            controller_uid=self.request.controller_uid,
            worker_uid=self.request.worker_uid,
            worker_gid=self.request.worker_gid,
            effective_capabilities=self.capabilities,
            has_cgroupfs_mount=self.cgroupfs_mount,
            open_cgroup_control_fds=self.control_fds,
            may_write_cgroupfs=self.may_write,
            pidfd_alive=self.report is None,
            phase=self.phase,
        )

    def release_pre_exec_worker(self, identity: PreExecWorkerIdentity) -> None:
        assert identity == self.identity
        self.phase = "running"

    def poll_termination(
        self, identity: PreExecWorkerIdentity
    ) -> WorkerTerminationReport | None:
        assert identity == self.identity
        return self.report

    def kill_via_pidfd(self, identity: PreExecWorkerIdentity) -> None:
        self.kill_calls += 1
        if self.report is None:
            self.report = self._report(signal=9)

    def _report(
        self, *, exit_code: int | None = None, signal: int | None = None
    ) -> WorkerTerminationReport:
        assert self.identity is not None
        return WorkerTerminationReport(
            worker_identity_sha256=pre_exec_worker_identity_sha256(self.identity),
            pid=self.identity.pid,
            pidfd_identity_sha256=self.identity.pidfd_identity_sha256,
            process_starttime_ticks=self.identity.process_starttime_ticks,
            exit_code=exit_code,
            term_signal=signal,
            waitid_code="CLD_EXITED" if exit_code is not None else "CLD_KILLED",
            wait_status_sha256=_digest(f"wait-{exit_code}-{signal}"),
            termination_evidence_sha256=_digest(
                f"termination-{exit_code}-{signal}"
            ),
            reaped=True,
        )

    def exit(
        self,
        *,
        exit_code: int | None = 0,
        signal: int | None = None,
        drain: bool = True,
        oom: bool = False,
    ) -> None:
        assert self.identity is not None and self.request is not None
        self.report = self._report(exit_code=exit_code, signal=signal)
        path = PurePosixPath(self.request.attempt_cgroup_path)
        if oom:
            self.fs.files[path / "memory.events.local"] = "max 1\noom 1\noom_kill 1\n"
        if drain:
            self.fs.set_membership(path, None)


def _runner(
    *,
    caps: BudgetCaps | None = None,
    manifest: LinuxIsolationManifest | None = None,
    fs: FakeCgroupFileSystem | None = None,
    max_drain_polls: int = 5,
) -> tuple[LinuxCgroupRunner, FakeCgroupFileSystem, FakeBootstrap, FakeClock]:
    active_manifest = manifest or _manifest()
    active_caps = caps or _caps()
    filesystem = fs or FakeCgroupFileSystem(
        controller_uid=active_manifest.controller_uid
    )
    bootstrap = FakeBootstrap(filesystem)
    clock = FakeClock()
    numeric = _digest("numeric-profiles")
    source = _digest("runner-source")
    run_spec = _digest("protocol-run-spec")
    authorization, bindings = _activation(
        active_manifest,
        numeric=numeric,
        source=source,
        run_spec=run_spec,
    )
    runner = LinuxCgroupRunner(
        manifest=active_manifest,
        caps=active_caps,
        attempt_id="attempt-0",
        filesystem=filesystem,
        bootstrap=bootstrap,
        clock=clock,
        authorization=authorization,
        protocol_run_spec_sha256=run_spec,
        activation_bindings=bindings,
        numeric_budget_profiles_sha256=numeric,
        expected_exact_budget_profile_sha256=exact_budget_profile_sha256(
            active_caps
        ),
        budget_harness_source_sha256=source,
        max_drain_polls=max_drain_polls,
        drain_poll_interval_ns=1,
    )
    return runner, filesystem, bootstrap, clock


def _prepare_start(
    **kwargs: object,
) -> tuple[LinuxCgroupRunner, FakeCgroupFileSystem, FakeBootstrap, FakeClock]:
    runner, fs, bootstrap, clock = _runner(**kwargs)
    runner.prepare()
    runner.start_worker(
        method_id="method-a",
        worker_spec_sha256=_digest("worker-spec"),
        input_artifact_sha256=_digest("input"),
    )
    return runner, fs, bootstrap, clock


def test_strict_parsers_and_id_set_round_trip() -> None:
    assert parse_cpu_stat_usage_ns("usage_usec 7\nuser_usec 4\nsystem_usec 3\n") == 7_000
    assert parse_memory_peak_bytes("19\n") == 19
    assert parse_memory_events_local("max 1\noom 2\noom_kill 1\n").oom_kill == 1
    assert parse_id_set("cpus", "0-2,5\n") == (0, 1, 2, 5)
    assert format_id_set((0, 1, 2, 5)) == "0-2,5"
    with pytest.raises(A2LinuxRunnerError):
        parse_cpu_stat_usage_ns("usage_usec 01\n")
    with pytest.raises(A2LinuxRunnerError):
        parse_memory_events_local("oom_kill 0\n")


def test_constructor_checks_activation_and_exact_caps_before_filesystem_io() -> None:
    manifest = _manifest()
    caps = _caps()
    fs = FakeCgroupFileSystem()
    bootstrap = FakeBootstrap(fs)
    numeric = _digest("numeric")
    source = _digest("source")
    run_spec = _digest("run-spec")
    authorization, bindings = _activation(
        manifest,
        numeric=numeric,
        source=source,
        run_spec=run_spec,
    )
    with pytest.raises(A2LinuxRunnerError, match="exact budget profile"):
        LinuxCgroupRunner(
            manifest=manifest,
            caps=caps,
            attempt_id="attempt-0",
            filesystem=fs,
            bootstrap=bootstrap,
            clock=FakeClock(),
            authorization=authorization,
            protocol_run_spec_sha256=run_spec,
            activation_bindings=bindings,
            numeric_budget_profiles_sha256=numeric,
            expected_exact_budget_profile_sha256=_digest("wrong-caps"),
            budget_harness_source_sha256=source,
        )
    assert fs.calls == 0


def test_synthetic_authorization_binds_run_spec_and_rejects_raw_closure() -> None:
    manifest = _manifest()
    caps = _caps()
    numeric = _digest("numeric")
    source = _digest("source")
    run_spec = _digest("run-spec")
    authorization, bindings = _activation(
        manifest,
        numeric=numeric,
        source=source,
        run_spec=run_spec,
    )

    def construct(
        *,
        protocol: str,
        active_bindings: dict[str, str],
        authority: object = authorization,
    ) -> None:
        fs = FakeCgroupFileSystem()
        LinuxCgroupRunner(
            manifest=manifest,
            caps=caps,
            attempt_id="attempt-0",
            filesystem=fs,
            bootstrap=FakeBootstrap(fs),
            clock=FakeClock(),
            authorization=authority,  # type: ignore[arg-type]
            protocol_run_spec_sha256=protocol,
            activation_bindings=active_bindings,
            numeric_budget_profiles_sha256=numeric,
            expected_exact_budget_profile_sha256=exact_budget_profile_sha256(caps),
            budget_harness_source_sha256=source,
        )

    with pytest.raises(A2LinuxRunnerError, match="another run spec"):
        construct(protocol=_digest("transplanted-run-spec"), active_bindings=bindings)
    missing = dict(bindings)
    missing.pop("analysis-harness-source")
    with pytest.raises(A2LinuxRunnerError, match="exact closure"):
        construct(protocol=run_spec, active_bindings=missing)
    raw_closure = ActivationClosure(
        activation_id="caller-constructible-raw-closure",
        protocol_sha256=run_spec,
        activated_utc="2026-07-26T12:00:00Z",
        bindings=tuple(
            ActivationBinding(name=name, sha256=bindings[name])
            for name in REQUIRED_BINDING_NAMES
        ),
    )
    with pytest.raises(TypeError, match="SyntheticActivationValidation"):
        construct(
            protocol=run_spec,
            active_bindings=bindings,
            authority=raw_closure,
        )


def test_public_runner_has_no_pid_attachment_or_manual_poll_api() -> None:
    runner, _, _, _ = _runner()
    assert not hasattr(runner, "attach_stopped_worker")
    assert not hasattr(runner, "poll")
    assert not hasattr(runner, "terminate_for_discrete_cap")


def test_pre_exec_bootstrap_is_zero_history_and_runner_never_writes_membership() -> None:
    runner, fs, bootstrap, _ = _prepare_start()
    assert runner.state == "running"
    assert bootstrap.request is not None
    assert all(path.name not in {"cgroup.procs", "cgroup.threads"} for path, _ in fs.writes)
    assert bootstrap.request.exact_budget_profile_sha256 == exact_budget_profile_sha256(_caps())


def test_bootstrap_cost_is_charged_and_initial_cap_is_arbitrated() -> None:
    runner, fs, bootstrap, _ = _runner(caps=_caps(core_time_ns=2_000))
    runner.prepare()
    bootstrap.bootstrap_usage_usec = 2
    runner.start_worker(
        method_id="method-a",
        worker_spec_sha256=_digest("worker-spec"),
        input_artifact_sha256=_digest("input"),
    )
    assert runner.state == "terminated"
    assert runner.terminal_outcome is not None
    assert runner.terminal_outcome.outcome_code == "work-cap"
    assert runner.terminal_outcome.final_observation.core_time_ns == 2_000
    assert (PurePosixPath(runner.attempt_path) / "cgroup.procs", "321\n") not in fs.writes


@pytest.mark.parametrize(
    ("exit_code", "signal", "classification", "outcome_code"),
    [
        (0, None, "clean-exit", "clean-exit"),
        (7, None, "nonzero-exit", "nonzero-exit"),
        (None, 15, "signal", "signal"),
    ],
)
def test_natural_termination_classification(
    exit_code: int | None,
    signal: int | None,
    classification: str,
    outcome_code: str,
) -> None:
    runner, _, bootstrap, _ = _prepare_start()
    bootstrap.exit(exit_code=exit_code, signal=signal)
    outcome = runner.run_watchdog()
    assert outcome.classification == classification
    assert outcome.outcome_code == outcome_code


def test_oom_requires_cgroup_counter_and_sigkill_evidence() -> None:
    runner, _, bootstrap, _ = _prepare_start()
    bootstrap.exit(exit_code=None, signal=9, oom=True)
    outcome = runner.run_watchdog()
    assert outcome.classification == "oom-kill"
    assert outcome.outcome_code == "oom-kill"
    assert outcome.final_memory_events.oom_kill == 1


@pytest.mark.parametrize(
    "memory_events",
    [
        "max 1\noom 0\noom_kill 0\n",
        "max 0\noom 1\noom_kill 0\n",
    ],
)
def test_denied_or_nonfatal_memory_event_can_never_be_clean_success(
    memory_events: str,
) -> None:
    runner, fs, bootstrap, _ = _prepare_start()
    bootstrap.exit(exit_code=0)
    path = PurePosixPath(runner.attempt_path) / "memory.events.local"
    fs.files[path] = memory_events
    outcome = runner.run_watchdog()
    assert outcome.classification == "memory-cap-event"
    assert outcome.outcome_code == "memory-cap"


def test_terminal_outcome_rejects_clean_exit_with_signal_report() -> None:
    runner, _, bootstrap, _ = _prepare_start()
    bootstrap.exit(exit_code=0)
    outcome = runner.run_watchdog()
    signal_report = replace(
        outcome.termination_report,
        exit_code=None,
        term_signal=15,
        waitid_code="CLD_KILLED",
    )
    with pytest.raises(A2LinuxRunnerError, match="zero exit report"):
        replace(outcome, termination_report=signal_report)


def test_trusted_bootstrap_is_clone3_into_cgroup_only() -> None:
    assert TRUSTED_BOOTSTRAP_MECHANISMS == (
        "clone3-clone-into-cgroup-pidfd",
    )


def test_empty_cgroup_without_pidfd_wait_is_escape_not_success() -> None:
    runner, fs, bootstrap, _ = _prepare_start()
    assert bootstrap.identity is not None
    fs.set_membership(PurePosixPath(runner.attempt_path), None)
    outcome = runner.run_watchdog()
    assert outcome.classification == "escape"
    assert outcome.outcome_code == "escape"
    assert bootstrap.kill_calls == 1


def test_worker_exit_while_cgroup_remains_populated_is_control_failure() -> None:
    runner, _, bootstrap, _ = _prepare_start()
    bootstrap.exit(exit_code=0, drain=False)
    outcome = runner.run_watchdog()
    assert outcome.classification == "control-invariant-failure"
    assert outcome.outcome_code == "control-invariant-failure"


@pytest.mark.parametrize(
    "mutation",
    ["capability", "descendant", "cgroupfs", "control-fd", "writable"],
)
def test_worker_privilege_and_whole_tree_invariants_fail_closed(mutation: str) -> None:
    runner, fs, bootstrap, _ = _runner()
    runner.prepare()
    if mutation == "capability":
        bootstrap.capabilities = ("CAP_SYS_ADMIN",)
    elif mutation == "descendant":
        bootstrap.descendants = (444,)
    elif mutation == "cgroupfs":
        bootstrap.cgroupfs_mount = True
    elif mutation == "control-fd":
        bootstrap.control_fds = 1
    else:
        bootstrap.may_write = True
    with pytest.raises(A2LinuxRunnerError, match="pre-exec worker invariant"):
        runner.start_worker(
            method_id="method-a",
            worker_spec_sha256=_digest("worker-spec"),
            input_artifact_sha256=_digest("input"),
        )
    assert runner.terminal_outcome is not None
    assert runner.terminal_outcome.outcome_code == "control-invariant-failure"
    assert not any(path.name == "cgroup.procs" for path, _ in fs.writes)


def test_recurring_inode_or_control_configuration_drift_is_terminal() -> None:
    runner, fs, _, _ = _prepare_start()
    path = PurePosixPath(runner.attempt_path) / "memory.max"
    fs.identities[path] = replace(fs.identities[path], inode=9_999)
    with pytest.raises(A2LinuxRunnerError, match="control-node identity"):
        runner.run_watchdog()
    assert runner.state == "broken"


def test_owned_watchdog_rejects_late_monitoring() -> None:
    runner, _, _, clock = _prepare_start()
    clock.overshoot_ns = 1_000_001
    outcome = runner.run_watchdog()
    assert outcome.outcome_code == "infrastructure-failure"
    assert any(
        dict(event.details).get("violation_code") == "watchdog-deadline-missed"
        for event in runner.lifecycle_ledger().events
    )


def test_final_exit_race_is_reread_stabilized_rearbitrated_and_retained() -> None:
    caps = _caps(core_time_ns=3_000)
    runner, fs, bootstrap, _ = _prepare_start(caps=caps)
    path = PurePosixPath(runner.attempt_path)
    fs.set_totals(path, usage_usec=1, memory=10)
    bootstrap.exit(exit_code=0)
    fs.mutate_on_cpu_read = fs.cpu_reads + 2
    fs.mutation = lambda: fs.set_totals(path, usage_usec=3, memory=20)
    outcome = runner.run_watchdog()
    assert outcome.final_observation.core_time_ns == 3_000
    assert outcome.final_observation.peak_RSS_bytes == 20
    assert outcome.outcome_code == "work-cap"
    kinds = tuple(event.event_kind for event in runner.lifecycle_ledger().events)
    assert "final-accounting" in kinds
    assert "final-cap-observed" in kinds


def test_event_kind_state_details_and_dfa_are_exact() -> None:
    runner, _, _, _ = _prepare_start()
    ledger = runner.lifecycle_ledger()
    with pytest.raises(A2LinuxRunnerError, match="kind/state"):
        replace(ledger.events[-1], state="stopping")
    with pytest.raises(A2LinuxRunnerError, match="detail schema"):
        replace(ledger.events[-1], details=())
    event_one = ledger.events[1]
    forged_details = event_one.details
    forged_two = replace(
        ledger.events[2],
        event_kind="cgroup-prepared",
        state="prepared",
        details=forged_details,
        detail_sha256=hashlib.sha256(
            json.dumps(
                dict(forged_details),
                sort_keys=True,
                separators=(",", ":"),
            ).encode("ascii")
        ).hexdigest(),
    )
    forged = (ledger.events[0], event_one, forged_two)
    with pytest.raises(A2LinuxRunnerError, match="event-kind DFA"):
        RunnerLifecycleLedger(
            attempt_id=ledger.attempt_id,
            evidence_bindings=ledger.evidence_bindings,
            caps=ledger.caps,
            final_state="prepared",
            events=forged,
            event_chain_head_sha256=lifecycle_event_sha256(forged_two),
            terminal_outcome_sha256=None,
        )


def test_full_cap_vector_changes_bindings_and_lifecycle_chain() -> None:
    first, _, _, _ = _runner(caps=_caps(verifier_calls=2))
    second, _, _, _ = _runner(caps=_caps(verifier_calls=3))
    first.prepare()
    second.prepare()
    assert runner_evidence_bindings_sha256(first.evidence_bindings) != runner_evidence_bindings_sha256(second.evidence_bindings)
    assert lifecycle_ledger_sha256(first.lifecycle_ledger()) != lifecycle_ledger_sha256(second.lifecycle_ledger())


def test_combined_receipt_binds_discrete_and_continuous_evidence() -> None:
    runner, _, bootstrap, _ = _prepare_start()
    bootstrap.exit(exit_code=0)
    outcome = runner.run_watchdog()
    final = outcome.final_observation
    ledger = BudgetLedger(
        profile_id=_caps().profile_id,
        method_id="method-a",
        family_id="family-a",
        group_id="group-a",
        case_id="case-a",
        attempt_id="attempt-0",
        start_wall_ns=0,
        start_core_ns=0,
        final_snapshot=BudgetSnapshot(
            core_time_ns=final.core_time_ns,
            wall_time_ns=final.wall_time_ns,
            peak_RSS_bytes=final.peak_RSS_bytes,
            verifier_calls=0,
            tree_candidates=0,
            complete_schedule_candidates=0,
            solver_queries=0,
            persistent_state_bytes=0,
        ),
        events=(),
        stop_code="completed",
        stop_dimension=None,
        exceeded_dimensions=(),
        verified_incumbent_sha256=None,
        event_chain_head_sha256=None,
    )
    receipt = runner.build_attempt_receipt(ledger, budget_caps=_caps())
    assert not receipt.confirmatory_eligible
    assert "opaque-external-authorization-unavailable" in (
        receipt.ineligibility_reasons
    )
    assert "synthetic-structure-only-authorization" in receipt.ineligibility_reasons
    assert receipt.budget_stop_code == "completed"
    with pytest.raises(A2LinuxRunnerError, match="cap vector"):
        runner.build_attempt_receipt(
            ledger,
            budget_caps=_caps(verifier_calls=3),
        )


def test_receipt_rejects_over_cap_snapshot_without_supporting_events() -> None:
    runner, _, bootstrap, _ = _prepare_start()
    bootstrap.exit(exit_code=0)
    outcome = runner.run_watchdog()
    final = outcome.final_observation
    fabricated = BudgetLedger(
        profile_id=_caps().profile_id,
        method_id="method-a",
        family_id="family-a",
        group_id="group-a",
        case_id="case-a",
        attempt_id="attempt-0",
        start_wall_ns=0,
        start_core_ns=0,
        final_snapshot=BudgetSnapshot(
            core_time_ns=final.core_time_ns,
            wall_time_ns=final.wall_time_ns,
            peak_RSS_bytes=final.peak_RSS_bytes,
            verifier_calls=999,
            tree_candidates=0,
            complete_schedule_candidates=0,
            solver_queries=0,
            persistent_state_bytes=0,
        ),
        events=(),
        stop_code="completed",
        stop_dimension=None,
        exceeded_dimensions=(),
        verified_incumbent_sha256=None,
        event_chain_head_sha256=None,
    )
    with pytest.raises(A2LinuxRunnerError, match="does not replay"):
        runner.build_attempt_receipt(fabricated, budget_caps=_caps())


def test_receipt_rejects_raw_discrete_work_cap_and_impossible_event_replay() -> None:
    runner, _, bootstrap, _ = _prepare_start()
    bootstrap.exit(exit_code=0)
    outcome = runner.run_watchdog()
    final = outcome.final_observation
    base_snapshot = BudgetSnapshot(
        core_time_ns=final.core_time_ns,
        wall_time_ns=final.wall_time_ns,
        peak_RSS_bytes=final.peak_RSS_bytes,
        verifier_calls=0,
        tree_candidates=0,
        complete_schedule_candidates=0,
        solver_queries=0,
        persistent_state_bytes=0,
    )
    raw_cap = BudgetLedger(
        profile_id=_caps().profile_id,
        method_id="method-a",
        family_id="family-a",
        group_id="group-a",
        case_id="case-a",
        attempt_id="attempt-0",
        start_wall_ns=0,
        start_core_ns=0,
        final_snapshot=base_snapshot,
        events=(),
        stop_code="work-cap",
        stop_dimension="verifier_calls",
        exceeded_dimensions=("verifier_calls",),
        verified_incumbent_sha256=None,
        event_chain_head_sha256=None,
    )
    with pytest.raises(A2LinuxRunnerError, match="opaque accountant"):
        runner.build_attempt_receipt(raw_cap, budget_caps=_caps())

    impossible_snapshot = replace(base_snapshot, verifier_calls=2)
    impossible_event = BudgetEvent(
        sequence=0,
        event_kind="verifier_calls",
        amount=1,
        identity_sha256=None,
        snapshot=impossible_snapshot,
        prior_event_sha256=None,
    )
    impossible = replace(
        raw_cap,
        final_snapshot=impossible_snapshot,
        events=(impossible_event,),
        stop_code="completed",
        stop_dimension=None,
        exceeded_dimensions=(),
        event_chain_head_sha256=budget_event_sha256(impossible_event),
    )
    with pytest.raises(A2LinuxRunnerError, match="does not replay"):
        runner.build_attempt_receipt(impossible, budget_caps=_caps())


def test_cleanup_preserves_terminal_ledger_and_removes_only_attempt_leaf() -> None:
    runner, fs, bootstrap, _ = _prepare_start()
    bootstrap.exit(exit_code=0)
    runner.run_watchdog()
    runner.cleanup()
    assert runner.state == "cleaned"
    assert PurePosixPath(runner.attempt_path) not in fs.directories
    assert runner.lifecycle_ledger().events[-1].event_kind == "cgroup-cleaned"
