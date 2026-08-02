"""Fail-closed Linux cgroup-v2 process-tree contract for prospective A2.

The public v2 runner is intentionally not a shell wrapper and never accepts
an existing PID.  An injected, trusted bootstrap creates the worker directly
inside a fresh cgroup leaf behind a pre-exec gate and returns pidfd-backed,
start-time-bound, whole-thread identity evidence before any method import or
method work is released.

Ordinary unit tests use injected in-memory adapters.  Merely importing this
module performs no host I/O, creates no cgroup, starts no process, and grants
no A2 activation or cohort access.

``memory.peak`` is exposed under the existing A2 budget dimension name
``peak_RSS_bytes`` for compatibility with :mod:`a2_budget`.  Linux cgroup-v2
``memory.peak`` is whole-cgroup charged memory, not a literal sum of process
RSS; that naming mismatch must remain explicit in any activated protocol.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import PurePosixPath
import re
import stat
import sys
import time
from typing import Protocol

from .a2_activation import SyntheticActivationValidation
from .a2_budget import (
    BUDGET_DIMENSIONS,
    CONTINUOUS_CAP_PRIORITY,
    WORK_DIMENSIONS,
    BudgetCaps,
    BudgetEvent,
    BudgetLedger,
    budget_event_sha256,
    budget_ledger_sha256,
    budget_snapshot_record,
)


_LEGACY_RUNNER_MANIFEST_SCHEMA = "waferqeq.a2-linux-isolation-manifest"
_LEGACY_RUNNER_LIFECYCLE_SCHEMA = "waferqeq.a2-linux-runner-lifecycle"
_LEGACY_RUNNER_VERSION = 1
REQUIRED_CONTROLLERS = ("cpu", "cpuset", "memory")
REQUIRED_CGROUP_TYPE = "domain"
NETWORK_POLICY = "dedicated-network-namespace-loopback-only-no-routes"
FROZEN_THREAD_ENVIRONMENT = tuple(
    sorted(
        (
            ("BLIS_NUM_THREADS", "1"),
            ("MKL_NUM_THREADS", "1"),
            ("NUMEXPR_NUM_THREADS", "1"),
            ("OMP_DYNAMIC", "FALSE"),
            ("OMP_NUM_THREADS", "1"),
            ("OPENBLAS_NUM_THREADS", "1"),
            ("VECLIB_MAXIMUM_THREADS", "1"),
        )
    )
)
_LEGACY_RUNNER_STATES = (
    "broken",
    "cleaned",
    "new",
    "prepared",
    "running",
    "stopping",
    "terminated",
)
_LEGACY_LIFECYCLE_EVENT_KINDS = (
    "cap-observed",
    "cgroup-cleaned",
    "cgroup-drained",
    "cgroup-prepared",
    "kill-requested",
    "parent-validated",
    "runner-broken",
    "sample",
    "worker-attached",
    "worker-exited",
)
_LEGACY_ALLOWED_STATE_TRANSITIONS = {
    "new": {"new", "prepared", "stopping", "broken"},
    "prepared": {"prepared", "running", "stopping", "broken"},
    "running": {"running", "stopping", "terminated", "broken"},
    "stopping": {"stopping", "terminated", "broken"},
    "terminated": {"terminated", "cleaned", "broken"},
    "cleaned": {"cleaned"},
    "broken": {"broken"},
}
MAX_SIGNED_COUNTER = (1 << 63) - 1
MAX_ID_SET_MEMBERS = 1_000_000
_ATTEMPT_ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
_COUNTER_KEY_PATTERN = re.compile(r"[a-z][a-z0-9_]*")
_ENVIRONMENT_KEY_PATTERN = re.compile(r"[A-Z][A-Z0-9_]*")
_EMPTY_DETAIL_SHA256 = hashlib.sha256(b"{}").hexdigest()


class A2LinuxRunnerError(ValueError):
    """Raised when isolation, accounting, or lifecycle evidence is unsafe."""


class CgroupFileSystem(Protocol):
    """Minimal cgroup filesystem adapter; no generic file creation API."""

    def mount_type(self, path: PurePosixPath) -> str | None: ...

    def lstat_kind(self, path: PurePosixPath) -> str: ...

    def read_text(self, path: PurePosixPath) -> str: ...

    def write_text(self, path: PurePosixPath, value: str) -> None: ...

    def mkdir(self, path: PurePosixPath) -> None: ...

    def rmdir(self, path: PurePosixPath) -> None: ...

    def child_directories(self, path: PurePosixPath) -> tuple[str, ...]: ...

    def node_identity(self, path: PurePosixPath) -> CgroupNodeIdentity: ...


class _RemovedProcessAdapterContract(Protocol):
    """Historical attachment contract; retained only for source archaeology."""

    def inspect_stopped_worker(self, pid: int) -> _LegacyWorkerIsolationReport: ...

    def cgroup_path(self, pid: int) -> str: ...

    def resume_worker(self, pid: int, process_identity_sha256: str) -> None: ...


class ClockAdapter(Protocol):
    def monotonic_ns(self) -> int: ...

    def sleep_ns(self, duration_ns: int) -> None: ...


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _nonnegative(name: str, value: object) -> None:
    if not _is_int(value) or value < 0:
        raise A2LinuxRunnerError(f"{name} must be a nonnegative integer")
    if value > MAX_SIGNED_COUNTER:
        raise A2LinuxRunnerError(f"{name} exceeds the signed 64-bit evidence limit")


def _positive(name: str, value: object) -> None:
    if not _is_int(value) or value <= 0:
        raise A2LinuxRunnerError(f"{name} must be a positive integer")
    if value > MAX_SIGNED_COUNTER:
        raise A2LinuxRunnerError(f"{name} exceeds the signed 64-bit evidence limit")


def _identifier(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise A2LinuxRunnerError(f"{name} must be a nonempty string")
    if any(ord(character) < 0x21 or ord(character) > 0x7E for character in value):
        raise A2LinuxRunnerError(
            f"{name} must contain only non-whitespace printable ASCII"
        )


def _sha256(name: str, value: object) -> None:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
        or value == "0" * 64
    ):
        raise A2LinuxRunnerError(f"{name} must be a nonzero lowercase SHA-256 digest")


def _canonical_json_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _detail_sha256(record: object) -> str:
    return hashlib.sha256(_canonical_json_bytes(record)).hexdigest()


def _canonical_absolute_path(name: str, value: object) -> PurePosixPath:
    if not isinstance(value, str) or not value:
        raise A2LinuxRunnerError(f"{name} must be a nonempty string")
    if "\\" in value:
        raise A2LinuxRunnerError(f"{name} must use POSIX separators")
    if value.startswith("//") or "//" in value:
        raise A2LinuxRunnerError(f"{name} cannot contain repeated separators")
    raw_parts = value.split("/")
    if any(part in {".", ".."} for part in raw_parts):
        raise A2LinuxRunnerError(f"{name} cannot contain dot components")
    parsed = PurePosixPath(value)
    if not parsed.is_absolute() or str(parsed) != value:
        raise A2LinuxRunnerError(f"{name} must be a canonical absolute POSIX path")
    return parsed


def _is_descendant(path: PurePosixPath, parent: PurePosixPath) -> bool:
    return len(path.parts) > len(parent.parts) and path.parts[: len(parent.parts)] == (
        parent.parts
    )


def validate_attempt_id(value: object) -> str:
    if not isinstance(value, str) or _ATTEMPT_ID_PATTERN.fullmatch(value) is None:
        raise A2LinuxRunnerError(
            "attempt_id must be 1-64 lowercase ASCII letters, digits, dot, "
            "underscore, or hyphen and must begin with a letter or digit"
        )
    if value in {".", ".."}:
        raise A2LinuxRunnerError("attempt_id cannot be a dot component")
    return value


def _canonical_decimal(name: str, value: str) -> int:
    if not isinstance(value, str) or not value:
        raise A2LinuxRunnerError(f"{name} is empty")
    if value != "0" and value.startswith("0"):
        raise A2LinuxRunnerError(f"{name} is not a canonical decimal integer")
    if any(character not in "0123456789" for character in value):
        raise A2LinuxRunnerError(f"{name} must be an unsigned decimal integer")
    parsed = int(value)
    _nonnegative(name, parsed)
    return parsed


def _single_line(name: str, text: object) -> str:
    if not isinstance(text, str):
        raise TypeError(f"{name} must be text")
    if text.endswith("\n"):
        text = text[:-1]
    if not text or "\n" in text or "\r" in text:
        raise A2LinuxRunnerError(f"{name} must contain one nonempty line")
    try:
        text.encode("ascii")
    except UnicodeEncodeError as error:
        raise A2LinuxRunnerError(f"{name} must be ASCII") from error
    return text


def parse_memory_peak_bytes(text: str) -> int:
    """Parse the exact numeric cgroup-v2 ``memory.peak`` format."""

    return _canonical_decimal("memory.peak", _single_line("memory.peak", text))


def _parse_counter_map(name: str, text: object) -> dict[str, int]:
    if not isinstance(text, str):
        raise TypeError(f"{name} must be text")
    try:
        text.encode("ascii")
    except UnicodeEncodeError as error:
        raise A2LinuxRunnerError(f"{name} must be ASCII") from error
    if not text or not text.endswith("\n"):
        raise A2LinuxRunnerError(f"{name} must end in one newline")
    lines = text[:-1].split("\n")
    if not lines or any(not line for line in lines):
        raise A2LinuxRunnerError(f"{name} contains an empty line")
    counters: dict[str, int] = {}
    for line in lines:
        pieces = line.split(" ")
        if len(pieces) != 2 or _COUNTER_KEY_PATTERN.fullmatch(pieces[0]) is None:
            raise A2LinuxRunnerError(f"{name} contains an invalid counter line")
        key, raw_value = pieces
        if key in counters:
            raise A2LinuxRunnerError(f"{name} contains duplicate counter {key!r}")
        counters[key] = _canonical_decimal(f"{name} {key}", raw_value)
    return counters


def parse_cpu_stat_usage_ns(text: str) -> int:
    """Return cgroup process-tree CPU usage converted exactly usec -> ns."""

    counters = _parse_counter_map("cpu.stat", text)
    if "usage_usec" not in counters:
        raise A2LinuxRunnerError("cpu.stat lacks usage_usec")
    usage_usec = counters["usage_usec"]
    if usage_usec > MAX_SIGNED_COUNTER // 1_000:
        raise A2LinuxRunnerError("cpu.stat usage exceeds the nanosecond limit")
    return usage_usec * 1_000


def _parse_space_tokens(name: str, text: str) -> tuple[str, ...]:
    line = _single_line(name, text)
    tokens = line.split(" ")
    if any(
        not token or _COUNTER_KEY_PATTERN.fullmatch(token) is None for token in tokens
    ):
        raise A2LinuxRunnerError(f"{name} contains an invalid token")
    if len(tokens) != len(set(tokens)):
        raise A2LinuxRunnerError(f"{name} contains duplicate tokens")
    return tuple(sorted(tokens))


def format_id_set(values: tuple[int, ...]) -> str:
    if (
        not isinstance(values, tuple)
        or not values
        or values != tuple(sorted(values))
        or len(values) != len(set(values))
    ):
        raise A2LinuxRunnerError("ID set must be nonempty, sorted, and unique")
    for value in values:
        _nonnegative("ID set member", value)
    ranges: list[str] = []
    start = values[0]
    end = start
    for value in values[1:]:
        if value == end + 1:
            end = value
            continue
        ranges.append(str(start) if start == end else f"{start}-{end}")
        start = value
        end = value
    ranges.append(str(start) if start == end else f"{start}-{end}")
    return ",".join(ranges)


def parse_id_set(name: str, text: str) -> tuple[int, ...]:
    line = _single_line(name, text)
    values: list[int] = []
    for component in line.split(","):
        if not component:
            raise A2LinuxRunnerError(f"{name} contains an empty range")
        endpoints = component.split("-")
        if len(endpoints) == 1:
            start = end = _canonical_decimal(name, endpoints[0])
        elif len(endpoints) == 2:
            start = _canonical_decimal(name, endpoints[0])
            end = _canonical_decimal(name, endpoints[1])
            if start >= end:
                raise A2LinuxRunnerError(f"{name} range is empty or descending")
        else:
            raise A2LinuxRunnerError(f"{name} contains an invalid range")
        if end - start + 1 > MAX_ID_SET_MEMBERS - len(values):
            raise A2LinuxRunnerError(f"{name} exceeds the ID-set size limit")
        values.extend(range(start, end + 1))
    result = tuple(values)
    if result != tuple(sorted(set(result))):
        raise A2LinuxRunnerError(f"{name} ranges overlap or are out of order")
    if format_id_set(result) != line:
        raise A2LinuxRunnerError(f"{name} is not in canonical range form")
    return result


def parse_cgroup_populated(text: str) -> bool:
    counters = _parse_counter_map("cgroup.events", text)
    if "populated" not in counters:
        raise A2LinuxRunnerError("cgroup.events lacks populated")
    if counters["populated"] not in {0, 1}:
        raise A2LinuxRunnerError("cgroup.events populated must be zero or one")
    return bool(counters["populated"])


@dataclass(frozen=True, slots=True)
class _LegacyLinuxIsolationManifest:
    manifest_id: str
    cgroup_root: str
    delegated_parent: str
    cpu_ids: tuple[int, ...]
    host_manifest_sha256: str
    frequency_policy_manifest_sha256: str
    network_policy_manifest_sha256: str
    thread_environment: tuple[tuple[str, str], ...] = FROZEN_THREAD_ENVIRONMENT
    network_policy: str = NETWORK_POLICY
    required_controllers: tuple[str, ...] = REQUIRED_CONTROLLERS
    required_cgroup_type: str = REQUIRED_CGROUP_TYPE
    version: int = _LEGACY_RUNNER_VERSION
    schema: str = _LEGACY_RUNNER_MANIFEST_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != _LEGACY_RUNNER_MANIFEST_SCHEMA:
            raise A2LinuxRunnerError("unsupported isolation manifest schema")
        if not _is_int(self.version) or self.version != _LEGACY_RUNNER_VERSION:
            raise A2LinuxRunnerError("unsupported isolation manifest version")
        _identifier("manifest_id", self.manifest_id)
        root = _canonical_absolute_path("cgroup_root", self.cgroup_root)
        parent = _canonical_absolute_path("delegated_parent", self.delegated_parent)
        if not _is_descendant(parent, root):
            raise A2LinuxRunnerError(
                "delegated_parent must be a strict descendant of cgroup_root"
            )
        if (
            not isinstance(self.cpu_ids, tuple)
            or not self.cpu_ids
            or self.cpu_ids != tuple(sorted(self.cpu_ids))
            or len(self.cpu_ids) != len(set(self.cpu_ids))
        ):
            raise A2LinuxRunnerError("cpu_ids must be nonempty, sorted, and unique")
        for cpu_id in self.cpu_ids:
            _nonnegative("cpu_id", cpu_id)
        for name in (
            "host_manifest_sha256",
            "frequency_policy_manifest_sha256",
            "network_policy_manifest_sha256",
        ):
            _sha256(name, getattr(self, name))
        if self.thread_environment != FROZEN_THREAD_ENVIRONMENT:
            raise A2LinuxRunnerError("thread environment differs from the frozen set")
        if self.network_policy != NETWORK_POLICY:
            raise A2LinuxRunnerError("network policy differs from the frozen policy")
        if self.required_controllers != REQUIRED_CONTROLLERS:
            raise A2LinuxRunnerError("required controller set differs")
        if self.required_cgroup_type != REQUIRED_CGROUP_TYPE:
            raise A2LinuxRunnerError("required cgroup type differs")


def _legacy_isolation_manifest_record(
    manifest: _LegacyLinuxIsolationManifest,
) -> dict[str, object]:
    if not isinstance(manifest, _LegacyLinuxIsolationManifest):
        raise TypeError("manifest must be a legacy LinuxIsolationManifest")
    return {
        "schema": manifest.schema,
        "version": manifest.version,
        "manifest_id": manifest.manifest_id,
        "cgroup_root": manifest.cgroup_root,
        "delegated_parent": manifest.delegated_parent,
        "cpu_ids": list(manifest.cpu_ids),
        "host_manifest_sha256": manifest.host_manifest_sha256,
        "frequency_policy_manifest_sha256": (manifest.frequency_policy_manifest_sha256),
        "network_policy_manifest_sha256": (manifest.network_policy_manifest_sha256),
        "thread_environment": {
            key: value for key, value in manifest.thread_environment
        },
        "network_policy": manifest.network_policy,
        "required_controllers": list(manifest.required_controllers),
        "required_cgroup_type": manifest.required_cgroup_type,
    }


def _legacy_encode_isolation_manifest_bytes(
    manifest: _LegacyLinuxIsolationManifest,
) -> bytes:
    return _canonical_json_bytes(_legacy_isolation_manifest_record(manifest))


def _legacy_isolation_manifest_sha256(
    manifest: _LegacyLinuxIsolationManifest,
) -> str:
    return hashlib.sha256(
        _legacy_encode_isolation_manifest_bytes(manifest)
    ).hexdigest()


def _legacy_require_runner_activation_bindings(
    *,
    manifest: _LegacyLinuxIsolationManifest,
    activation_bindings: Mapping[str, str],
    numeric_budget_profiles_sha256: str,
    budget_harness_source_sha256: str,
) -> None:
    """Cross-check runner artifacts against named activation bindings.

    This is a pure equality guard, not an authorization function.  Its input
    mapping must come from an independently validated ``ActivationClosure``.
    It prevents a caller from validating three syntactically valid digests
    independently and then running with semantically different artifacts.
    """

    if not isinstance(manifest, _LegacyLinuxIsolationManifest):
        raise TypeError("manifest must be a legacy LinuxIsolationManifest")
    if not isinstance(activation_bindings, Mapping):
        raise TypeError("activation_bindings must be a mapping")
    _sha256("numeric_budget_profiles_sha256", numeric_budget_profiles_sha256)
    _sha256("budget_harness_source_sha256", budget_harness_source_sha256)
    expected = {
        "host-environment-isolation-manifest": _legacy_isolation_manifest_sha256(
            manifest
        ),
        "numeric-budget-profiles": numeric_budget_profiles_sha256,
        "budget-harness-source": budget_harness_source_sha256,
    }
    for name, expected_digest in expected.items():
        if name not in activation_bindings:
            raise A2LinuxRunnerError(
                f"activation closure lacks runner binding {name!r}"
            )
        observed_digest = activation_bindings[name]
        _sha256(f"activation binding {name}", observed_digest)
        if observed_digest != expected_digest:
            raise A2LinuxRunnerError(
                f"activation binding {name!r} names a different artifact"
            )


@dataclass(frozen=True, slots=True)
class _LegacyWorkerIsolationReport:
    pid: int
    process_identity_sha256: str
    cpu_affinity: tuple[int, ...]
    thread_environment: tuple[tuple[str, str], ...]
    network_policy_manifest_sha256: str
    stopped: bool

    def __post_init__(self) -> None:
        _positive("worker PID", self.pid)
        _sha256("process_identity_sha256", self.process_identity_sha256)
        if (
            not isinstance(self.cpu_affinity, tuple)
            or not self.cpu_affinity
            or self.cpu_affinity != tuple(sorted(self.cpu_affinity))
            or len(self.cpu_affinity) != len(set(self.cpu_affinity))
        ):
            raise A2LinuxRunnerError(
                "worker CPU affinity must be nonempty, sorted, and unique"
            )
        for cpu_id in self.cpu_affinity:
            _nonnegative("worker CPU", cpu_id)
        if (
            not isinstance(self.thread_environment, tuple)
            or self.thread_environment != tuple(sorted(self.thread_environment))
            or len(self.thread_environment) != len(set(self.thread_environment))
        ):
            raise A2LinuxRunnerError(
                "worker thread environment must be sorted and unique"
            )
        keys: list[str] = []
        for key, value in self.thread_environment:
            if _ENVIRONMENT_KEY_PATTERN.fullmatch(key) is None:
                raise A2LinuxRunnerError("worker environment key is invalid")
            _identifier(f"worker environment {key}", value)
            keys.append(key)
        if len(keys) != len(set(keys)):
            raise A2LinuxRunnerError("worker environment keys must be unique")
        _sha256(
            "worker network_policy_manifest_sha256",
            self.network_policy_manifest_sha256,
        )
        if not isinstance(self.stopped, bool):
            raise TypeError("worker stopped must be bool")


def _legacy_worker_isolation_report_record(
    report: _LegacyWorkerIsolationReport,
) -> dict[str, object]:
    if not isinstance(report, _LegacyWorkerIsolationReport):
        raise TypeError("report must be a legacy WorkerIsolationReport")
    return {
        "pid": report.pid,
        "process_identity_sha256": report.process_identity_sha256,
        "cpu_affinity": list(report.cpu_affinity),
        "thread_environment": {key: value for key, value in report.thread_environment},
        "network_policy_manifest_sha256": (report.network_policy_manifest_sha256),
        "stopped": report.stopped,
    }


def _legacy_worker_isolation_report_sha256(
    report: _LegacyWorkerIsolationReport,
) -> str:
    return hashlib.sha256(
        _canonical_json_bytes(_legacy_worker_isolation_report_record(report))
    ).hexdigest()


@dataclass(frozen=True, slots=True)
class ParentCgroupProbe:
    controllers: tuple[str, ...]
    subtree_control: tuple[str, ...]
    effective_cpu_ids: tuple[int, ...]
    effective_memory_node_ids: tuple[int, ...]
    cgroup_type: str

    def __post_init__(self) -> None:
        if self.controllers != tuple(sorted(set(self.controllers))):
            raise A2LinuxRunnerError("probe controllers are not canonical")
        if self.subtree_control != tuple(sorted(set(self.subtree_control))):
            raise A2LinuxRunnerError("probe subtree controls are not canonical")
        for name, values in (
            ("effective CPUs", self.effective_cpu_ids),
            ("effective memory nodes", self.effective_memory_node_ids),
        ):
            if (
                not isinstance(values, tuple)
                or not values
                or values != tuple(sorted(set(values)))
            ):
                raise A2LinuxRunnerError(f"{name} are not canonical")
            for value in values:
                _nonnegative(name, value)
        if self.cgroup_type != REQUIRED_CGROUP_TYPE:
            raise A2LinuxRunnerError("probe cgroup type is not domain")


def _parent_probe_record(probe: ParentCgroupProbe) -> dict[str, object]:
    return {
        "controllers": list(probe.controllers),
        "subtree_control": list(probe.subtree_control),
        "effective_cpu_ids": list(probe.effective_cpu_ids),
        "effective_memory_node_ids": list(probe.effective_memory_node_ids),
        "cgroup_type": probe.cgroup_type,
    }


@dataclass(frozen=True, slots=True)
class ContinuousCapDecision:
    stop_code: str
    primary_dimension: str
    exceeded_dimensions: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.primary_dimension not in CONTINUOUS_CAP_PRIORITY:
            raise A2LinuxRunnerError("continuous primary dimension is invalid")
        expected_code = (
            "memory-cap"
            if self.primary_dimension == "peak_RSS_bytes"
            else "wall-cap"
            if self.primary_dimension == "wall_time_ns"
            else "work-cap"
        )
        if self.stop_code != expected_code:
            raise A2LinuxRunnerError("continuous stop code differs from a2_budget")
        expected = tuple(
            name for name in BUDGET_DIMENSIONS if name in set(self.exceeded_dimensions)
        )
        if not expected or self.exceeded_dimensions != expected:
            raise A2LinuxRunnerError("continuous exceeded dimensions are not canonical")
        if self.primary_dimension not in self.exceeded_dimensions:
            raise A2LinuxRunnerError("continuous primary dimension is not exceeded")


def arbitrate_continuous_caps(
    *,
    core_time_ns: int,
    wall_time_ns: int,
    peak_RSS_bytes: int,
    caps: BudgetCaps,
) -> ContinuousCapDecision | None:
    """Use the exact continuous-cap thresholds and priority in ``a2_budget``."""

    if not isinstance(caps, BudgetCaps):
        raise TypeError("caps must be BudgetCaps")
    observations = {
        "core_time_ns": core_time_ns,
        "wall_time_ns": wall_time_ns,
        "peak_RSS_bytes": peak_RSS_bytes,
    }
    for name, value in observations.items():
        _nonnegative(name, value)
    exceeded_set = {
        name
        for name in CONTINUOUS_CAP_PRIORITY
        if observations[name] >= getattr(caps, name)
    }
    if not exceeded_set:
        return None
    primary = next(name for name in CONTINUOUS_CAP_PRIORITY if name in exceeded_set)
    stop_code = (
        "memory-cap"
        if primary == "peak_RSS_bytes"
        else "wall-cap"
        if primary == "wall_time_ns"
        else "work-cap"
    )
    exceeded = tuple(name for name in BUDGET_DIMENSIONS if name in exceeded_set)
    return ContinuousCapDecision(
        stop_code=stop_code,
        primary_dimension=primary,
        exceeded_dimensions=exceeded,
    )


@dataclass(frozen=True, slots=True)
class RunnerObservation:
    wall_time_ns: int
    core_time_ns: int
    peak_RSS_bytes: int
    cap_decision: ContinuousCapDecision | None

    def __post_init__(self) -> None:
        for name in ("wall_time_ns", "core_time_ns", "peak_RSS_bytes"):
            _nonnegative(name, getattr(self, name))
        if self.cap_decision is not None and not isinstance(
            self.cap_decision, ContinuousCapDecision
        ):
            raise TypeError("cap_decision must be a ContinuousCapDecision")


@dataclass(frozen=True, slots=True)
class _LegacyLifecycleEvent:
    attempt_id: str
    isolation_manifest_sha256: str
    sequence: int
    event_kind: str
    state: str
    monotonic_ns: int
    core_time_ns: int
    memory_peak_bytes: int
    detail_sha256: str
    prior_event_sha256: str | None

    def __post_init__(self) -> None:
        validate_attempt_id(self.attempt_id)
        _sha256(
            "event isolation_manifest_sha256",
            self.isolation_manifest_sha256,
        )
        _nonnegative("event sequence", self.sequence)
        if self.event_kind not in _LEGACY_LIFECYCLE_EVENT_KINDS:
            raise A2LinuxRunnerError("lifecycle event kind is invalid")
        if self.state not in _LEGACY_RUNNER_STATES:
            raise A2LinuxRunnerError("lifecycle event state is invalid")
        for name in ("monotonic_ns", "core_time_ns", "memory_peak_bytes"):
            _nonnegative(name, getattr(self, name))
        _sha256("event detail_sha256", self.detail_sha256)
        if self.prior_event_sha256 is None:
            if self.sequence != 0:
                raise A2LinuxRunnerError(
                    "only the first lifecycle event may omit its predecessor"
                )
        else:
            _sha256("prior_event_sha256", self.prior_event_sha256)
            if self.sequence == 0:
                raise A2LinuxRunnerError(
                    "first lifecycle event cannot name a predecessor"
                )


def _legacy_lifecycle_event_record(
    event: _LegacyLifecycleEvent,
) -> dict[str, object]:
    if not isinstance(event, _LegacyLifecycleEvent):
        raise TypeError("event must be a legacy LifecycleEvent")
    return {
        "attempt_id": event.attempt_id,
        "isolation_manifest_sha256": event.isolation_manifest_sha256,
        "sequence": event.sequence,
        "event_kind": event.event_kind,
        "state": event.state,
        "monotonic_ns": event.monotonic_ns,
        "core_time_ns": event.core_time_ns,
        "memory_peak_bytes": event.memory_peak_bytes,
        "detail_sha256": event.detail_sha256,
        "prior_event_sha256": event.prior_event_sha256,
    }


def _legacy_lifecycle_event_sha256(event: _LegacyLifecycleEvent) -> str:
    return hashlib.sha256(
        _canonical_json_bytes(_legacy_lifecycle_event_record(event))
    ).hexdigest()


@dataclass(frozen=True, slots=True)
class _LegacyRunnerLifecycleLedger:
    attempt_id: str
    isolation_manifest_sha256: str
    final_state: str
    events: tuple[_LegacyLifecycleEvent, ...]
    event_chain_head_sha256: str | None
    version: int = _LEGACY_RUNNER_VERSION
    schema: str = _LEGACY_RUNNER_LIFECYCLE_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != _LEGACY_RUNNER_LIFECYCLE_SCHEMA:
            raise A2LinuxRunnerError("unsupported lifecycle schema")
        if not _is_int(self.version) or self.version != _LEGACY_RUNNER_VERSION:
            raise A2LinuxRunnerError("unsupported lifecycle version")
        validate_attempt_id(self.attempt_id)
        _sha256(
            "lifecycle isolation_manifest_sha256",
            self.isolation_manifest_sha256,
        )
        if self.final_state not in _LEGACY_RUNNER_STATES:
            raise A2LinuxRunnerError("lifecycle final state is invalid")
        if not isinstance(self.events, tuple):
            raise TypeError("lifecycle events must be a tuple")
        prior: str | None = None
        prior_state = "new"
        prior_monotonic = 0
        prior_core = 0
        prior_memory = 0
        for sequence, event in enumerate(self.events):
            if not isinstance(event, _LegacyLifecycleEvent):
                raise TypeError("lifecycle must contain legacy events")
            if event.attempt_id != self.attempt_id:
                raise A2LinuxRunnerError("lifecycle event attempt transplant")
            if event.isolation_manifest_sha256 != self.isolation_manifest_sha256:
                raise A2LinuxRunnerError("lifecycle event manifest transplant")
            if event.sequence != sequence or event.prior_event_sha256 != prior:
                raise A2LinuxRunnerError("lifecycle event hash chain is broken")
            if event.state not in _LEGACY_ALLOWED_STATE_TRANSITIONS[prior_state]:
                raise A2LinuxRunnerError("lifecycle state transition is invalid")
            if (
                event.monotonic_ns < prior_monotonic
                or event.core_time_ns < prior_core
                or event.memory_peak_bytes < prior_memory
            ):
                raise A2LinuxRunnerError("lifecycle counters moved backwards")
            prior = _legacy_lifecycle_event_sha256(event)
            prior_state = event.state
            prior_monotonic = event.monotonic_ns
            prior_core = event.core_time_ns
            prior_memory = event.memory_peak_bytes
        if self.event_chain_head_sha256 != prior:
            raise A2LinuxRunnerError("lifecycle event-chain head is inconsistent")
        observed_final = "new" if not self.events else self.events[-1].state
        if self.final_state != observed_final:
            raise A2LinuxRunnerError("lifecycle final state is inconsistent")


def _legacy_lifecycle_ledger_record(
    ledger: _LegacyRunnerLifecycleLedger,
) -> dict[str, object]:
    if not isinstance(ledger, _LegacyRunnerLifecycleLedger):
        raise TypeError("ledger must be a legacy RunnerLifecycleLedger")
    return {
        "schema": ledger.schema,
        "version": ledger.version,
        "attempt_id": ledger.attempt_id,
        "isolation_manifest_sha256": ledger.isolation_manifest_sha256,
        "final_state": ledger.final_state,
        "events": [
            _legacy_lifecycle_event_record(event) for event in ledger.events
        ],
        "event_chain_head_sha256": ledger.event_chain_head_sha256,
    }


def _legacy_encode_lifecycle_ledger_bytes(
    ledger: _LegacyRunnerLifecycleLedger,
) -> bytes:
    return _canonical_json_bytes(_legacy_lifecycle_ledger_record(ledger))


def _legacy_lifecycle_ledger_sha256(
    ledger: _LegacyRunnerLifecycleLedger,
) -> str:
    return hashlib.sha256(
        _legacy_encode_lifecycle_ledger_bytes(ledger)
    ).hexdigest()


def _mountinfo_unescape(value: str) -> str:
    for encoded, decoded in (
        ("\\040", " "),
        ("\\011", "\t"),
        ("\\012", "\n"),
        ("\\134", "\\"),
    ):
        value = value.replace(encoded, decoded)
    return value


class _BaseLocalLinuxCgroupFileSystem:
    """Direct cgroup adapter used only when explicitly constructed on Linux."""

    _MAX_READ_BYTES = 1 << 20

    def __init__(self) -> None:
        if sys.platform != "linux":
            raise A2LinuxRunnerError("LocalLinuxCgroupFileSystem requires Linux")

    @staticmethod
    def _read_bytes(path: str, maximum: int) -> bytes:
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        try:
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = os.read(descriptor, min(65_536, maximum + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > maximum:
                    raise A2LinuxRunnerError(f"{path} exceeds the read limit")
        finally:
            os.close(descriptor)
        return b"".join(chunks)

    def mount_type(self, path: PurePosixPath) -> str | None:
        payload = self._read_bytes("/proc/self/mountinfo", self._MAX_READ_BYTES)
        try:
            text = payload.decode("ascii")
        except UnicodeDecodeError as error:
            raise A2LinuxRunnerError("/proc/self/mountinfo is not ASCII") from error
        for line in text.splitlines():
            if line.count(" - ") != 1:
                raise A2LinuxRunnerError("mountinfo contains an invalid line")
            before, after = line.split(" - ")
            before_fields = before.split(" ")
            after_fields = after.split(" ")
            if len(before_fields) < 6 or len(after_fields) < 3:
                raise A2LinuxRunnerError("mountinfo contains an incomplete line")
            mount_point = _mountinfo_unescape(before_fields[4])
            if mount_point == str(path):
                return after_fields[0]
        return None

    def lstat_kind(self, path: PurePosixPath) -> str:
        try:
            mode = os.lstat(str(path)).st_mode
        except FileNotFoundError:
            return "missing"
        if stat.S_ISLNK(mode):
            return "symlink"
        if stat.S_ISDIR(mode):
            return "directory"
        if stat.S_ISREG(mode):
            return "regular"
        return "other"

    def read_text(self, path: PurePosixPath) -> str:
        payload = self._read_bytes(str(path), self._MAX_READ_BYTES)
        try:
            return payload.decode("ascii")
        except UnicodeDecodeError as error:
            raise A2LinuxRunnerError(f"{path} is not ASCII") from error

    def write_text(self, path: PurePosixPath, value: str) -> None:
        try:
            payload = value.encode("ascii")
        except UnicodeEncodeError as error:
            raise A2LinuxRunnerError("cgroup write payload must be ASCII") from error
        flags = os.O_WRONLY | getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(str(path), flags)
        try:
            written = os.write(descriptor, payload)
        finally:
            os.close(descriptor)
        if written != len(payload):
            raise A2LinuxRunnerError(f"short cgroup write to {path}")

    def mkdir(self, path: PurePosixPath) -> None:
        os.mkdir(str(path), mode=0o700)

    def rmdir(self, path: PurePosixPath) -> None:
        os.rmdir(str(path))

    def child_directories(self, path: PurePosixPath) -> tuple[str, ...]:
        children: list[str] = []
        with os.scandir(str(path)) as entries:
            for entry in entries:
                if entry.is_symlink():
                    raise A2LinuxRunnerError(f"symlink found inside cgroup {path}")
                if entry.is_dir(follow_symlinks=False):
                    children.append(entry.name)
        return tuple(sorted(children))


class SystemMonotonicClock:
    def monotonic_ns(self) -> int:
        return time.monotonic_ns()

    def sleep_ns(self, duration_ns: int) -> None:
        _nonnegative("sleep duration", duration_ns)
        time.sleep(duration_ns / 1_000_000_000)


class _RemovedLegacyLinuxCgroupRunner:
    """Non-instantiable historical implementation replaced by the v2 runner."""

    def __init__(
        self,
        *,
        manifest: _LegacyLinuxIsolationManifest,
        expected_manifest_sha256: str,
        caps: BudgetCaps,
        attempt_id: str,
        filesystem: CgroupFileSystem,
        processes: _RemovedProcessAdapterContract,
        clock: ClockAdapter,
        max_drain_polls: int = 100,
        drain_poll_interval_ns: int = 1_000_000,
    ) -> None:
        if not isinstance(manifest, _LegacyLinuxIsolationManifest):
            raise TypeError("manifest must be a legacy LinuxIsolationManifest")
        _sha256("expected_manifest_sha256", expected_manifest_sha256)
        actual_manifest_digest = _legacy_isolation_manifest_sha256(manifest)
        if actual_manifest_digest != expected_manifest_sha256:
            raise A2LinuxRunnerError("isolation manifest digest mismatch")
        if not isinstance(caps, BudgetCaps):
            raise TypeError("caps must be BudgetCaps")
        validate_attempt_id(attempt_id)
        _positive("max_drain_polls", max_drain_polls)
        _nonnegative("drain_poll_interval_ns", drain_poll_interval_ns)
        for adapter_name, adapter, methods in (
            (
                "filesystem",
                filesystem,
                (
                    "mount_type",
                    "lstat_kind",
                    "read_text",
                    "write_text",
                    "mkdir",
                    "rmdir",
                    "child_directories",
                ),
            ),
            (
                "processes",
                processes,
                (
                    "inspect_stopped_worker",
                    "cgroup_path",
                    "resume_worker",
                ),
            ),
            ("clock", clock, ("monotonic_ns", "sleep_ns")),
        ):
            for method in methods:
                if not callable(getattr(adapter, method, None)):
                    raise TypeError(f"{adapter_name} lacks callable {method}")
        self._manifest = manifest
        self._manifest_sha256 = actual_manifest_digest
        self._caps = caps
        self._attempt_id = attempt_id
        self._filesystem = filesystem
        self._processes = processes
        self._clock = clock
        self._max_drain_polls = max_drain_polls
        self._drain_poll_interval_ns = drain_poll_interval_ns
        self._root = PurePosixPath(manifest.cgroup_root)
        self._parent = PurePosixPath(manifest.delegated_parent)
        self._attempt_path = self._parent / f"a2-{attempt_id}"
        if not _is_descendant(self._attempt_path, self._parent):
            raise A2LinuxRunnerError("attempt path escaped delegated parent")
        self._state = "new"
        self._events: list[_LegacyLifecycleEvent] = []
        self._parent_probe: ParentCgroupProbe | None = None
        self._attempt_created = False
        self._start_monotonic_ns: int | None = None
        self._start_cpu_total_ns: int | None = None
        self._last_wall_ns = 0
        self._last_core_ns = 0
        self._last_memory_peak_bytes = 0

    @property
    def state(self) -> str:
        return self._state

    @property
    def attempt_path(self) -> str:
        return str(self._attempt_path)

    def _clock_now(self) -> int:
        value = self._clock.monotonic_ns()
        _nonnegative("monotonic clock", value)
        if self._events and value < self._events[-1].monotonic_ns:
            raise A2LinuxRunnerError("monotonic clock moved backwards")
        return value

    def _append_event(
        self,
        event_kind: str,
        state: str,
        *,
        detail_sha256: str = _EMPTY_DETAIL_SHA256,
        allow_clock_fallback: bool = False,
    ) -> None:
        if event_kind not in _LEGACY_LIFECYCLE_EVENT_KINDS:
            raise A2LinuxRunnerError("attempted to append an unknown event")
        if state not in _LEGACY_ALLOWED_STATE_TRANSITIONS[self._state]:
            raise A2LinuxRunnerError("attempted an invalid runner state transition")
        _sha256("detail_sha256", detail_sha256)
        prior = (
            None
            if not self._events
            else _legacy_lifecycle_event_sha256(self._events[-1])
        )
        try:
            event_time_ns = self._clock_now()
        except Exception:
            if not allow_clock_fallback:
                raise
            event_time_ns = 0 if not self._events else self._events[-1].monotonic_ns
        event = _LegacyLifecycleEvent(
            attempt_id=self._attempt_id,
            isolation_manifest_sha256=self._manifest_sha256,
            sequence=len(self._events),
            event_kind=event_kind,
            state=state,
            monotonic_ns=event_time_ns,
            core_time_ns=self._last_core_ns,
            memory_peak_bytes=self._last_memory_peak_bytes,
            detail_sha256=detail_sha256,
            prior_event_sha256=prior,
        )
        self._events.append(event)
        self._state = state

    def lifecycle_ledger(self) -> _LegacyRunnerLifecycleLedger:
        head = (
            None
            if not self._events
            else _legacy_lifecycle_event_sha256(self._events[-1])
        )
        return _LegacyRunnerLifecycleLedger(
            attempt_id=self._attempt_id,
            isolation_manifest_sha256=self._manifest_sha256,
            final_state=self._state,
            events=tuple(self._events),
            event_chain_head_sha256=head,
        )

    def _path_chain(self, path: PurePosixPath) -> tuple[PurePosixPath, ...]:
        if not path.is_absolute():
            raise A2LinuxRunnerError("internal cgroup path is not absolute")
        current = PurePosixPath("/")
        chain = [current]
        for part in path.parts[1:]:
            current /= part
            chain.append(current)
        return tuple(chain)

    def _assert_no_symlinks(
        self,
        path: PurePosixPath,
        *,
        allow_missing_leaf: bool = False,
    ) -> None:
        for index, component in enumerate(self._path_chain(path)):
            kind = self._filesystem.lstat_kind(component)
            is_leaf = index == len(path.parts) - 1
            if kind == "symlink":
                raise A2LinuxRunnerError(
                    f"symlink forbidden in cgroup path {component}"
                )
            if kind == "missing" and allow_missing_leaf and is_leaf:
                return
            if kind == "missing":
                raise A2LinuxRunnerError(f"cgroup path component missing: {component}")
            if not is_leaf and kind != "directory":
                raise A2LinuxRunnerError(
                    f"cgroup path ancestor is not a directory: {component}"
                )

    def _require_directory(self, path: PurePosixPath) -> None:
        self._assert_no_symlinks(path)
        if self._filesystem.lstat_kind(path) != "directory":
            raise A2LinuxRunnerError(f"required cgroup directory missing: {path}")

    def _require_regular_file(self, path: PurePosixPath) -> None:
        self._assert_no_symlinks(path)
        if self._filesystem.lstat_kind(path) != "regular":
            raise A2LinuxRunnerError(f"required cgroup file missing: {path}")

    def _read(self, directory: PurePosixPath, name: str) -> str:
        path = directory / name
        self._require_regular_file(path)
        return self._filesystem.read_text(path)

    def _write(self, directory: PurePosixPath, name: str, value: str) -> None:
        path = directory / name
        self._require_regular_file(path)
        self._filesystem.write_text(path, value)

    def validate_parent(self) -> ParentCgroupProbe:
        if self._state != "new":
            raise A2LinuxRunnerError("parent validation requires new runner state")
        if self._filesystem.mount_type(self._root) != "cgroup2":
            raise A2LinuxRunnerError("configured cgroup_root is not a cgroup2 mount")
        self._require_directory(self._root)
        self._require_directory(self._parent)
        root_cgroup_type = _single_line(
            "root cgroup.type", self._read(self._root, "cgroup.type")
        )
        if root_cgroup_type != REQUIRED_CGROUP_TYPE:
            raise A2LinuxRunnerError("cgroup2 root is not a domain cgroup")
        root_controllers = _parse_space_tokens(
            "root cgroup.controllers",
            self._read(self._root, "cgroup.controllers"),
        )
        parent_controllers = _parse_space_tokens(
            "parent cgroup.controllers",
            self._read(self._parent, "cgroup.controllers"),
        )
        subtree_control = _parse_space_tokens(
            "parent cgroup.subtree_control",
            self._read(self._parent, "cgroup.subtree_control"),
        )
        required = set(REQUIRED_CONTROLLERS)
        if not required.issubset(root_controllers):
            raise A2LinuxRunnerError("cgroup2 mount lacks a required controller")
        if not required.issubset(parent_controllers):
            raise A2LinuxRunnerError("delegated parent lacks a required controller")
        if not required.issubset(subtree_control):
            raise A2LinuxRunnerError(
                "delegated parent has not enabled every required controller"
            )
        cgroup_type = _single_line(
            "parent cgroup.type", self._read(self._parent, "cgroup.type")
        )
        if cgroup_type != REQUIRED_CGROUP_TYPE:
            raise A2LinuxRunnerError("delegated parent is not a domain cgroup")
        if parse_cgroup_populated(self._read(self._parent, "cgroup.events")):
            raise A2LinuxRunnerError(
                "delegated parent is already populated by another workload"
            )
        child_cgroups = self._filesystem.child_directories(self._parent)
        if child_cgroups:
            raise A2LinuxRunnerError("delegated parent already contains child cgroups")
        effective_cpus = parse_id_set(
            "parent cpuset.cpus.effective",
            self._read(self._parent, "cpuset.cpus.effective"),
        )
        effective_mems = parse_id_set(
            "parent cpuset.mems.effective",
            self._read(self._parent, "cpuset.mems.effective"),
        )
        if not set(self._manifest.cpu_ids).issubset(effective_cpus):
            raise A2LinuxRunnerError(
                "manifest CPU affinity exceeds delegated effective CPUs"
            )
        self._require_regular_file(self._parent / "cgroup.kill")
        if self._filesystem.lstat_kind(self._attempt_path) != "missing":
            raise A2LinuxRunnerError("attempt cgroup path already exists")
        self._assert_no_symlinks(self._attempt_path, allow_missing_leaf=True)
        probe = ParentCgroupProbe(
            controllers=parent_controllers,
            subtree_control=subtree_control,
            effective_cpu_ids=effective_cpus,
            effective_memory_node_ids=effective_mems,
            cgroup_type=cgroup_type,
        )
        self._parent_probe = probe
        self._append_event(
            "parent-validated",
            "new",
            detail_sha256=_detail_sha256(_parent_probe_record(probe)),
        )
        return probe

    def _current_totals(self) -> tuple[int, int]:
        cpu_total_ns = parse_cpu_stat_usage_ns(
            self._read(self._attempt_path, "cpu.stat")
        )
        memory_peak = parse_memory_peak_bytes(
            self._read(self._attempt_path, "memory.peak")
        )
        return cpu_total_ns, memory_peak

    def _refresh_after_drain(self) -> None:
        if self._start_cpu_total_ns is None:
            return
        cpu_total_ns, memory_peak_bytes = self._current_totals()
        if cpu_total_ns < self._start_cpu_total_ns:
            raise A2LinuxRunnerError("final cgroup CPU usage moved backwards")
        core_time_ns = cpu_total_ns - self._start_cpu_total_ns
        if core_time_ns < self._last_core_ns:
            raise A2LinuxRunnerError("final core time moved backwards")
        if memory_peak_bytes < self._last_memory_peak_bytes:
            raise A2LinuxRunnerError("final memory.peak moved backwards")
        self._last_core_ns = core_time_ns
        self._last_memory_peak_bytes = memory_peak_bytes
        if self._start_monotonic_ns is None:
            return
        try:
            monotonic_now = self._clock.monotonic_ns()
            _nonnegative("final monotonic clock", monotonic_now)
        except Exception:
            return
        if monotonic_now < self._start_monotonic_ns:
            return
        wall_time_ns = monotonic_now - self._start_monotonic_ns
        if wall_time_ns >= self._last_wall_ns:
            self._last_wall_ns = wall_time_ns

    def _mark_broken(self, detail: object) -> None:
        if self._state == "broken":
            return
        self._append_event(
            "runner-broken",
            "broken",
            detail_sha256=_detail_sha256(detail),
            allow_clock_fallback=True,
        )

    def _kill_and_drain(self, reason: str) -> None:
        _identifier("termination reason", reason)
        if not self._attempt_created:
            raise A2LinuxRunnerError("cannot kill an uncreated attempt cgroup")
        if self._state not in {"new", "prepared", "running", "stopping"}:
            raise A2LinuxRunnerError(
                f"cannot terminate runner from state {self._state!r}"
            )
        try:
            self._write(self._attempt_path, "cgroup.kill", "1\n")
            self._append_event(
                "kill-requested",
                "stopping",
                detail_sha256=_detail_sha256({"reason": reason}),
                allow_clock_fallback=True,
            )
            for poll in range(self._max_drain_polls):
                populated = parse_cgroup_populated(
                    self._read(self._attempt_path, "cgroup.events")
                )
                if not populated:
                    self._refresh_after_drain()
                    self._append_event(
                        "cgroup-drained",
                        "terminated",
                        detail_sha256=_detail_sha256({"polls_after_kill": poll}),
                        allow_clock_fallback=True,
                    )
                    return
                if poll + 1 < self._max_drain_polls:
                    self._clock.sleep_ns(self._drain_poll_interval_ns)
        except Exception as error:
            self._mark_broken(
                {
                    "operation": "whole-cgroup-kill",
                    "error_type": type(error).__name__,
                }
            )
            if isinstance(error, A2LinuxRunnerError):
                raise
            raise A2LinuxRunnerError("whole-cgroup kill failed") from error
        self._mark_broken(
            {
                "operation": "whole-cgroup-drain",
                "poll_limit": self._max_drain_polls,
            }
        )
        raise A2LinuxRunnerError("cgroup remained populated after whole-group kill")

    def prepare(self) -> ParentCgroupProbe:
        if self._state != "new":
            raise A2LinuxRunnerError("prepare requires new runner state")
        probe = self.validate_parent()
        try:
            self._filesystem.mkdir(self._attempt_path)
            self._attempt_created = True
            self._require_directory(self._attempt_path)
            if (
                _single_line(
                    "attempt cgroup.type",
                    self._read(self._attempt_path, "cgroup.type"),
                )
                != REQUIRED_CGROUP_TYPE
            ):
                raise A2LinuxRunnerError("attempt leaf is not a domain cgroup")
            for required_file in (
                "cgroup.events",
                "cgroup.kill",
                "cgroup.procs",
                "cpu.stat",
                "cpuset.cpus",
                "cpuset.cpus.effective",
                "cpuset.mems",
                "cpuset.mems.effective",
                "memory.max",
                "memory.oom.group",
                "memory.peak",
            ):
                self._require_regular_file(self._attempt_path / required_file)
            self._write(
                self._attempt_path,
                "cpuset.mems",
                format_id_set(probe.effective_memory_node_ids) + "\n",
            )
            self._write(
                self._attempt_path,
                "cpuset.cpus",
                format_id_set(self._manifest.cpu_ids) + "\n",
            )
            self._write(
                self._attempt_path,
                "memory.max",
                f"{self._caps.peak_RSS_bytes}\n",
            )
            self._write(self._attempt_path, "memory.oom.group", "1\n")
            if (
                parse_id_set(
                    "attempt cpuset.cpus.effective",
                    self._read(self._attempt_path, "cpuset.cpus.effective"),
                )
                != self._manifest.cpu_ids
            ):
                raise A2LinuxRunnerError("attempt effective CPU set differs")
            if (
                parse_id_set(
                    "attempt cpuset.mems.effective",
                    self._read(self._attempt_path, "cpuset.mems.effective"),
                )
                != probe.effective_memory_node_ids
            ):
                raise A2LinuxRunnerError("attempt effective memory-node set differs")
            if (
                _canonical_decimal(
                    "attempt memory.max",
                    _single_line(
                        "attempt memory.max",
                        self._read(self._attempt_path, "memory.max"),
                    ),
                )
                != self._caps.peak_RSS_bytes
            ):
                raise A2LinuxRunnerError("attempt memory.max readback differs")
            if (
                _canonical_decimal(
                    "attempt memory.oom.group",
                    _single_line(
                        "attempt memory.oom.group",
                        self._read(self._attempt_path, "memory.oom.group"),
                    ),
                )
                != 1
            ):
                raise A2LinuxRunnerError("memory.oom.group was not enabled")
            cpu_total, memory_peak = self._current_totals()
            if cpu_total != 0 or memory_peak != 0:
                raise A2LinuxRunnerError(
                    "fresh attempt cgroup contains nonzero resource history"
                )
            if parse_cgroup_populated(self._read(self._attempt_path, "cgroup.events")):
                raise A2LinuxRunnerError("fresh attempt cgroup is populated")
            self._append_event(
                "cgroup-prepared",
                "prepared",
                detail_sha256=_detail_sha256(
                    {
                        "attempt_path": str(self._attempt_path),
                        "cpu_ids": list(self._manifest.cpu_ids),
                        "memory_node_ids": list(probe.effective_memory_node_ids),
                        "memory_max_bytes": self._caps.peak_RSS_bytes,
                    }
                ),
            )
            return probe
        except Exception as error:
            if self._attempt_created and self._state != "broken":
                try:
                    self._kill_and_drain("prepare-failure")
                    self.cleanup()
                except Exception:
                    pass
            if self._state not in {"broken", "cleaned"}:
                self._mark_broken(
                    {
                        "operation": "prepare",
                        "error_type": type(error).__name__,
                    }
                )
            if isinstance(error, A2LinuxRunnerError):
                raise
            raise A2LinuxRunnerError("cgroup preparation failed") from error

    def _validate_worker_report(
        self,
        pid: int,
        report: _LegacyWorkerIsolationReport,
    ) -> None:
        if not isinstance(report, _LegacyWorkerIsolationReport):
            raise TypeError("process adapter must return legacy worker report")
        if report.pid != pid:
            raise A2LinuxRunnerError("worker report PID differs")
        if report.cpu_affinity != self._manifest.cpu_ids:
            raise A2LinuxRunnerError("worker CPU affinity differs from manifest")
        if report.thread_environment != self._manifest.thread_environment:
            raise A2LinuxRunnerError("worker thread environment differs from manifest")
        if (
            report.network_policy_manifest_sha256
            != self._manifest.network_policy_manifest_sha256
        ):
            raise A2LinuxRunnerError(
                "worker network-policy attestation differs from manifest"
            )
        if not report.stopped:
            raise A2LinuxRunnerError("worker must be stopped before cgroup attachment")

    def _legacy_attachment_removed(
        self, pid: int
    ) -> _LegacyWorkerIsolationReport:
        raise A2LinuxRunnerError(
            "external-PID attachment was removed; use trusted pre-exec bootstrap"
        )
        if self._state != "prepared":
            raise A2LinuxRunnerError("worker attachment requires prepared runner state")
        _positive("worker PID", pid)
        report = self._processes.inspect_stopped_worker(pid)
        self._validate_worker_report(pid, report)
        moved = False
        try:
            self._write(self._attempt_path, "cgroup.procs", f"{pid}\n")
            moved = True
            if self._processes.cgroup_path(pid) != str(self._attempt_path):
                raise A2LinuxRunnerError(
                    "worker did not enter the exact attempt cgroup"
                )
            repeated = self._processes.inspect_stopped_worker(pid)
            self._validate_worker_report(pid, repeated)
            if repeated != report:
                raise A2LinuxRunnerError(
                    "worker identity or isolation changed during attachment"
                )
            if not parse_cgroup_populated(
                self._read(self._attempt_path, "cgroup.events")
            ):
                raise A2LinuxRunnerError(
                    "attached worker did not populate attempt cgroup"
                )
            self._start_monotonic_ns = self._clock_now()
            self._start_cpu_total_ns, self._last_memory_peak_bytes = (
                self._current_totals()
            )
            self._last_wall_ns = 0
            self._last_core_ns = 0
            self._append_event(
                "worker-attached",
                "running",
                detail_sha256=_legacy_worker_isolation_report_sha256(report),
            )
            self._processes.resume_worker(
                pid,
                report.process_identity_sha256,
            )
            return report
        except Exception as error:
            if moved and self._state in {"prepared", "running"}:
                try:
                    self._kill_and_drain("worker-attachment-failure")
                except Exception:
                    pass
            if self._state not in {"broken", "terminated"}:
                self._mark_broken(
                    {
                        "operation": "worker-attachment",
                        "error_type": type(error).__name__,
                    }
                )
            if isinstance(error, A2LinuxRunnerError):
                raise
            raise A2LinuxRunnerError("worker attachment failed") from error

    def _observation(self) -> RunnerObservation:
        if self._start_monotonic_ns is None or self._start_cpu_total_ns is None:
            raise A2LinuxRunnerError("runner accounting baseline is absent")
        monotonic_now = self._clock_now()
        cpu_total_now, memory_peak_now = self._current_totals()
        if monotonic_now < self._start_monotonic_ns:
            raise A2LinuxRunnerError("monotonic clock preceded runner baseline")
        if cpu_total_now < self._start_cpu_total_ns:
            raise A2LinuxRunnerError("cgroup CPU usage moved backwards")
        wall_time = monotonic_now - self._start_monotonic_ns
        core_time = cpu_total_now - self._start_cpu_total_ns
        if (
            wall_time < self._last_wall_ns
            or core_time < self._last_core_ns
            or memory_peak_now < self._last_memory_peak_bytes
        ):
            raise A2LinuxRunnerError("runner resource counters moved backwards")
        self._last_wall_ns = wall_time
        self._last_core_ns = core_time
        self._last_memory_peak_bytes = memory_peak_now
        decision = arbitrate_continuous_caps(
            core_time_ns=core_time,
            wall_time_ns=wall_time,
            peak_RSS_bytes=memory_peak_now,
            caps=self._caps,
        )
        return RunnerObservation(
            wall_time_ns=wall_time,
            core_time_ns=core_time,
            peak_RSS_bytes=memory_peak_now,
            cap_decision=decision,
        )

    def _legacy_poll_removed(self) -> RunnerObservation:
        raise A2LinuxRunnerError(
            "legacy runner polling is permanently ineligible"
        )
        if self._state != "running":
            raise A2LinuxRunnerError("poll requires running state")
        try:
            observation = self._observation()
            self._append_event(
                "sample",
                "running",
                detail_sha256=_detail_sha256(
                    {
                        "core_time_ns": observation.core_time_ns,
                        "memory_peak_bytes": observation.peak_RSS_bytes,
                        "wall_time_ns": observation.wall_time_ns,
                    }
                ),
            )
            if observation.cap_decision is not None:
                decision = observation.cap_decision
                self._append_event(
                    "cap-observed",
                    "running",
                    detail_sha256=_detail_sha256(
                        {
                            "exceeded_dimensions": list(decision.exceeded_dimensions),
                            "primary_dimension": decision.primary_dimension,
                            "stop_code": decision.stop_code,
                        }
                    ),
                )
                self._kill_and_drain(decision.stop_code)
                return observation
            if not parse_cgroup_populated(
                self._read(self._attempt_path, "cgroup.events")
            ):
                self._append_event(
                    "worker-exited",
                    "terminated",
                    detail_sha256=_detail_sha256({"reason": "natural-exit"}),
                )
            return observation
        except Exception as error:
            if self._state == "running":
                try:
                    self._kill_and_drain("accounting-failure")
                except Exception:
                    pass
            if self._state not in {"broken", "terminated"}:
                self._mark_broken(
                    {
                        "operation": "poll",
                        "error_type": type(error).__name__,
                    }
                )
            if isinstance(error, A2LinuxRunnerError):
                raise
            raise A2LinuxRunnerError("runner polling failed") from error

    def abort(self, reason: str) -> None:
        if self._state not in {"prepared", "running"}:
            raise A2LinuxRunnerError("abort requires prepared or running state")
        self._kill_and_drain(reason)

    def cleanup(self) -> None:
        if self._state != "terminated":
            raise A2LinuxRunnerError("cleanup requires terminated state")
        if parse_cgroup_populated(self._read(self._attempt_path, "cgroup.events")):
            raise A2LinuxRunnerError("cannot clean a populated cgroup")
        children = self._filesystem.child_directories(self._attempt_path)
        if children:
            raise A2LinuxRunnerError("cannot clean cgroup containing child cgroups")
        try:
            self._filesystem.rmdir(self._attempt_path)
        except Exception as error:
            self._mark_broken(
                {
                    "operation": "cgroup-cleanup",
                    "error_type": type(error).__name__,
                }
            )
            if isinstance(error, A2LinuxRunnerError):
                raise
            raise A2LinuxRunnerError("cgroup removal failed") from error
        self._attempt_created = False
        self._append_event(
            "cgroup-cleaned",
            "cleaned",
            detail_sha256=_detail_sha256({"attempt_path": str(self._attempt_path)}),
            allow_clock_fallback=True,
        )


# Hardened v2 contract.  The historical implementation above is deliberately
# private and its attachment entry point raises unconditionally.
HARDENED_MANIFEST_SCHEMA = "waferqeq.a2-linux-isolation-manifest-v2"
HARDENED_LIFECYCLE_SCHEMA = "waferqeq.a2-linux-runner-lifecycle-v2"
HARDENED_VERSION = 2
PRIVILEGE_POLICY = (
    "separate-controller-worker-uids-no-cgroupfs-no-control-fds-"
    "drop-all-capabilities-single-thread-no-descendants"
)
TRUSTED_BOOTSTRAP_MECHANISMS = (
    "clone3-clone-into-cgroup-pidfd",
)
HARDENED_REQUIRED_CONTROLLERS = ("cpu", "cpuset", "memory", "pids")
LEGACY_RUNNER_CONFIRMATORY_ELIGIBLE = False
TERMINATION_CLASSIFICATIONS = (
    "clean-exit",
    "control-invariant-failure",
    "escape",
    "memory-cap-event",
    "nonzero-exit",
    "oom-kill",
    "runner-kill",
    "signal",
)
TERMINAL_OUTCOME_CODES = (
    "clean-exit",
    "control-invariant-failure",
    "escape",
    "infrastructure-failure",
    "memory-cap",
    "nonzero-exit",
    "oom-kill",
    "signal",
    "wall-cap",
    "work-cap",
)


@dataclass(frozen=True, slots=True)
class HardenedLinuxIsolationManifest:
    manifest_id: str
    cgroup_root: str
    delegated_parent: str
    cpu_ids: tuple[int, ...]
    host_manifest_sha256: str
    frequency_policy_manifest_sha256: str
    network_policy_manifest_sha256: str
    controller_uid: int = 0
    worker_uid: int = 65_534
    worker_gid: int = 65_534
    monitor_interval_ns: int = 1_000_000
    maximum_monitor_lateness_ns: int = 1_000_000
    thread_environment: tuple[tuple[str, str], ...] = FROZEN_THREAD_ENVIRONMENT
    network_policy: str = NETWORK_POLICY
    privilege_policy: str = PRIVILEGE_POLICY
    trusted_bootstrap_mechanisms: tuple[str, ...] = TRUSTED_BOOTSTRAP_MECHANISMS
    required_controllers: tuple[str, ...] = HARDENED_REQUIRED_CONTROLLERS
    required_cgroup_type: str = REQUIRED_CGROUP_TYPE
    version: int = HARDENED_VERSION
    schema: str = HARDENED_MANIFEST_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != HARDENED_MANIFEST_SCHEMA:
            raise A2LinuxRunnerError("unsupported hardened manifest schema")
        if not _is_int(self.version) or self.version != HARDENED_VERSION:
            raise A2LinuxRunnerError("unsupported hardened manifest version")
        _identifier("manifest_id", self.manifest_id)
        root = _canonical_absolute_path("cgroup_root", self.cgroup_root)
        parent = _canonical_absolute_path("delegated_parent", self.delegated_parent)
        if not _is_descendant(parent, root):
            raise A2LinuxRunnerError(
                "delegated_parent must be a strict descendant of cgroup_root"
            )
        if (
            not isinstance(self.cpu_ids, tuple)
            or not self.cpu_ids
            or self.cpu_ids != tuple(sorted(set(self.cpu_ids)))
        ):
            raise A2LinuxRunnerError("cpu_ids must be nonempty, sorted, and unique")
        for cpu_id in self.cpu_ids:
            _nonnegative("cpu_id", cpu_id)
        for name in (
            "host_manifest_sha256",
            "frequency_policy_manifest_sha256",
            "network_policy_manifest_sha256",
        ):
            _sha256(name, getattr(self, name))
        for name in ("controller_uid", "worker_uid", "worker_gid"):
            _nonnegative(name, getattr(self, name))
        if self.controller_uid == self.worker_uid:
            raise A2LinuxRunnerError("controller and worker UIDs must differ")
        _positive("monitor_interval_ns", self.monitor_interval_ns)
        _nonnegative(
            "maximum_monitor_lateness_ns", self.maximum_monitor_lateness_ns
        )
        if self.thread_environment != FROZEN_THREAD_ENVIRONMENT:
            raise A2LinuxRunnerError("thread environment differs from the frozen set")
        if self.network_policy != NETWORK_POLICY:
            raise A2LinuxRunnerError("network policy differs from the frozen policy")
        if self.privilege_policy != PRIVILEGE_POLICY:
            raise A2LinuxRunnerError("worker privilege policy differs")
        if self.trusted_bootstrap_mechanisms != TRUSTED_BOOTSTRAP_MECHANISMS:
            raise A2LinuxRunnerError("trusted bootstrap mechanism set differs")
        if self.required_controllers != HARDENED_REQUIRED_CONTROLLERS:
            raise A2LinuxRunnerError("required controller set differs")
        if self.required_cgroup_type != REQUIRED_CGROUP_TYPE:
            raise A2LinuxRunnerError("required cgroup type differs")


LinuxIsolationManifest = HardenedLinuxIsolationManifest


def isolation_manifest_record(
    manifest: HardenedLinuxIsolationManifest,
) -> dict[str, object]:
    if not isinstance(manifest, HardenedLinuxIsolationManifest):
        raise TypeError("manifest must be a hardened LinuxIsolationManifest")
    return {
        "schema": manifest.schema,
        "version": manifest.version,
        "manifest_id": manifest.manifest_id,
        "cgroup_root": manifest.cgroup_root,
        "delegated_parent": manifest.delegated_parent,
        "cpu_ids": list(manifest.cpu_ids),
        "host_manifest_sha256": manifest.host_manifest_sha256,
        "frequency_policy_manifest_sha256": (
            manifest.frequency_policy_manifest_sha256
        ),
        "network_policy_manifest_sha256": manifest.network_policy_manifest_sha256,
        "controller_uid": manifest.controller_uid,
        "worker_uid": manifest.worker_uid,
        "worker_gid": manifest.worker_gid,
        "monitor_interval_ns": manifest.monitor_interval_ns,
        "maximum_monitor_lateness_ns": manifest.maximum_monitor_lateness_ns,
        "thread_environment": dict(manifest.thread_environment),
        "network_policy": manifest.network_policy,
        "privilege_policy": manifest.privilege_policy,
        "trusted_bootstrap_mechanisms": list(
            manifest.trusted_bootstrap_mechanisms
        ),
        "required_controllers": list(manifest.required_controllers),
        "required_cgroup_type": manifest.required_cgroup_type,
    }


def encode_isolation_manifest_bytes(
    manifest: HardenedLinuxIsolationManifest,
) -> bytes:
    return _canonical_json_bytes(isolation_manifest_record(manifest))


def isolation_manifest_sha256(manifest: HardenedLinuxIsolationManifest) -> str:
    return hashlib.sha256(encode_isolation_manifest_bytes(manifest)).hexdigest()


def exact_budget_profile_record(caps: BudgetCaps) -> dict[str, object]:
    if not isinstance(caps, BudgetCaps):
        raise TypeError("caps must be BudgetCaps")
    return {
        "schema": "waferqeq.a2-exact-budget-profile",
        "version": 1,
        "profile_id": caps.profile_id,
        **{name: getattr(caps, name) for name in BUDGET_DIMENSIONS},
    }


def exact_budget_profile_sha256(caps: BudgetCaps) -> str:
    return hashlib.sha256(
        _canonical_json_bytes(exact_budget_profile_record(caps))
    ).hexdigest()


@dataclass(frozen=True, slots=True)
class RunnerEvidenceBindings:
    activation_closure_sha256: str
    protocol_run_spec_sha256: str
    authorization_status: str
    authorization_evidence_eligible: bool
    isolation_manifest_sha256: str
    numeric_budget_profiles_sha256: str
    exact_budget_profile_sha256: str
    runner_source_sha256: str
    host_manifest_sha256: str

    def __post_init__(self) -> None:
        for name in (
            "activation_closure_sha256",
            "protocol_run_spec_sha256",
            "isolation_manifest_sha256",
            "numeric_budget_profiles_sha256",
            "exact_budget_profile_sha256",
            "runner_source_sha256",
            "host_manifest_sha256",
        ):
            _sha256(name, getattr(self, name))
        if self.authorization_status != "synthetic-structure-only":
            raise A2LinuxRunnerError("runner authorization status is invalid")
        if self.authorization_evidence_eligible is not False:
            raise A2LinuxRunnerError(
                "runner authorization cannot make evidence eligible"
            )


def runner_evidence_bindings_record(
    bindings: RunnerEvidenceBindings,
) -> dict[str, str]:
    if not isinstance(bindings, RunnerEvidenceBindings):
        raise TypeError("bindings must be RunnerEvidenceBindings")
    return {
        "activation_closure_sha256": bindings.activation_closure_sha256,
        "protocol_run_spec_sha256": bindings.protocol_run_spec_sha256,
        "authorization_status": bindings.authorization_status,
        "authorization_evidence_eligible": (
            bindings.authorization_evidence_eligible
        ),
        "isolation_manifest_sha256": bindings.isolation_manifest_sha256,
        "numeric_budget_profiles_sha256": (
            bindings.numeric_budget_profiles_sha256
        ),
        "exact_budget_profile_sha256": bindings.exact_budget_profile_sha256,
        "runner_source_sha256": bindings.runner_source_sha256,
        "host_manifest_sha256": bindings.host_manifest_sha256,
    }


def runner_evidence_bindings_sha256(bindings: RunnerEvidenceBindings) -> str:
    return hashlib.sha256(
        _canonical_json_bytes(runner_evidence_bindings_record(bindings))
    ).hexdigest()


def require_runner_activation_bindings(
    *,
    manifest: HardenedLinuxIsolationManifest,
    caps: BudgetCaps,
    authorization: SyntheticActivationValidation,
    protocol_run_spec_sha256: str,
    activation_bindings: Mapping[str, str],
    numeric_budget_profiles_sha256: str,
    expected_exact_budget_profile_sha256: str,
    budget_harness_source_sha256: str,
) -> RunnerEvidenceBindings:
    """Mandatory semantic closure guard used by the runner constructor."""

    if not isinstance(manifest, HardenedLinuxIsolationManifest):
        raise TypeError("manifest must be a hardened LinuxIsolationManifest")
    if not isinstance(caps, BudgetCaps):
        raise TypeError("caps must be BudgetCaps")
    if not isinstance(activation_bindings, Mapping):
        raise TypeError("activation_bindings must be a mapping")
    if not isinstance(authorization, SyntheticActivationValidation):
        raise TypeError(
            "authorization must be SyntheticActivationValidation; production "
            "authorization is unavailable"
        )
    for name, digest in (
        ("protocol_run_spec_sha256", protocol_run_spec_sha256),
        ("numeric_budget_profiles_sha256", numeric_budget_profiles_sha256),
        ("expected_exact_budget_profile_sha256", expected_exact_budget_profile_sha256),
        ("budget_harness_source_sha256", budget_harness_source_sha256),
    ):
        _sha256(name, digest)
    if authorization.protocol_sha256 != protocol_run_spec_sha256:
        raise A2LinuxRunnerError("synthetic authorization names another run spec")
    closure_bindings = {
        binding.name: binding.sha256 for binding in authorization.resolved_bindings
    }
    if dict(activation_bindings) != closure_bindings:
        raise A2LinuxRunnerError(
            "activation binding mapping differs from the exact closure"
        )
    computed_profile_digest = exact_budget_profile_sha256(caps)
    if computed_profile_digest != expected_exact_budget_profile_sha256:
        raise A2LinuxRunnerError("exact budget profile digest mismatch")
    expected_activation_bindings = {
        "host-environment-isolation-manifest": isolation_manifest_sha256(
            manifest
        ),
        "numeric-budget-profiles": numeric_budget_profiles_sha256,
        "budget-harness-source": budget_harness_source_sha256,
    }
    for name, expected_digest in expected_activation_bindings.items():
        if name not in activation_bindings:
            raise A2LinuxRunnerError(
                f"activation closure lacks runner binding {name!r}"
            )
        observed_digest = activation_bindings[name]
        _sha256(f"activation binding {name}", observed_digest)
        if observed_digest != expected_digest:
            raise A2LinuxRunnerError(
                f"activation binding {name!r} names a different artifact"
            )
    return RunnerEvidenceBindings(
        activation_closure_sha256=authorization.activation_closure_sha256,
        protocol_run_spec_sha256=protocol_run_spec_sha256,
        authorization_status=authorization.validation_status,
        authorization_evidence_eligible=authorization.evidence_eligible,
        isolation_manifest_sha256=isolation_manifest_sha256(manifest),
        numeric_budget_profiles_sha256=numeric_budget_profiles_sha256,
        exact_budget_profile_sha256=computed_profile_digest,
        runner_source_sha256=budget_harness_source_sha256,
        host_manifest_sha256=manifest.host_manifest_sha256,
    )


@dataclass(frozen=True, slots=True, order=True)
class CgroupNodeIdentity:
    device: int
    inode: int
    kind: str
    owner_uid: int
    owner_gid: int
    mode: int

    def __post_init__(self) -> None:
        _nonnegative("cgroup node device", self.device)
        _positive("cgroup node inode", self.inode)
        if self.kind not in {"directory", "regular"}:
            raise A2LinuxRunnerError("cgroup node identity kind is invalid")
        _nonnegative("cgroup node owner UID", self.owner_uid)
        _nonnegative("cgroup node owner GID", self.owner_gid)
        _nonnegative("cgroup node mode", self.mode)
        if self.mode > 0o7777:
            raise A2LinuxRunnerError("cgroup node mode exceeds POSIX permission bits")


def cgroup_node_identity_record(identity: CgroupNodeIdentity) -> dict[str, object]:
    return {
        "device": identity.device,
        "inode": identity.inode,
        "kind": identity.kind,
        "owner_uid": identity.owner_uid,
        "owner_gid": identity.owner_gid,
        "mode": identity.mode,
    }


def cgroup_node_identity_sha256(identity: CgroupNodeIdentity) -> str:
    return hashlib.sha256(
        _canonical_json_bytes(cgroup_node_identity_record(identity))
    ).hexdigest()


def _record_sha256(record: object) -> str:
    return hashlib.sha256(_canonical_json_bytes(record)).hexdigest()


def _canonical_string_pairs(
    name: str, values: tuple[tuple[str, str], ...]
) -> None:
    if not isinstance(values, tuple) or values != tuple(sorted(values)):
        raise A2LinuxRunnerError(f"{name} must be a sorted tuple")
    keys: list[str] = []
    for key, value in values:
        _identifier(f"{name} key", key)
        _identifier(f"{name} value", value)
        keys.append(key)
    if len(keys) != len(set(keys)):
        raise A2LinuxRunnerError(f"{name} keys must be unique")


@dataclass(frozen=True, slots=True)
class PreExecBootstrapRequest:
    attempt_id: str
    attempt_cgroup_path: str
    attempt_cgroup_identity_sha256: str
    runner_evidence_bindings_sha256: str
    exact_budget_profile_sha256: str
    protocol_run_spec_sha256: str
    method_id: str
    worker_spec_sha256: str
    input_artifact_sha256: str
    cpu_affinity: tuple[int, ...]
    thread_environment: tuple[tuple[str, str], ...]
    network_policy_manifest_sha256: str
    controller_uid: int
    worker_uid: int
    worker_gid: int
    privilege_policy: str = PRIVILEGE_POLICY
    allowed_mechanisms: tuple[str, ...] = TRUSTED_BOOTSTRAP_MECHANISMS

    def __post_init__(self) -> None:
        validate_attempt_id(self.attempt_id)
        _canonical_absolute_path(
            "bootstrap attempt_cgroup_path", self.attempt_cgroup_path
        )
        for name in (
            "attempt_cgroup_identity_sha256",
            "runner_evidence_bindings_sha256",
            "exact_budget_profile_sha256",
            "protocol_run_spec_sha256",
            "worker_spec_sha256",
            "input_artifact_sha256",
            "network_policy_manifest_sha256",
        ):
            _sha256(name, getattr(self, name))
        _identifier("method_id", self.method_id)
        if (
            not isinstance(self.cpu_affinity, tuple)
            or not self.cpu_affinity
            or self.cpu_affinity != tuple(sorted(set(self.cpu_affinity)))
        ):
            raise A2LinuxRunnerError("bootstrap CPU affinity is not canonical")
        for cpu_id in self.cpu_affinity:
            _nonnegative("bootstrap CPU", cpu_id)
        _canonical_string_pairs("bootstrap thread environment", self.thread_environment)
        for name in ("controller_uid", "worker_uid", "worker_gid"):
            _nonnegative(name, getattr(self, name))
        if self.controller_uid == self.worker_uid:
            raise A2LinuxRunnerError("bootstrap controller and worker UIDs match")
        if self.privilege_policy != PRIVILEGE_POLICY:
            raise A2LinuxRunnerError("bootstrap privilege policy differs")
        if self.allowed_mechanisms != TRUSTED_BOOTSTRAP_MECHANISMS:
            raise A2LinuxRunnerError("bootstrap mechanism set differs")


def pre_exec_bootstrap_request_record(
    request: PreExecBootstrapRequest,
) -> dict[str, object]:
    return {
        "attempt_id": request.attempt_id,
        "attempt_cgroup_path": request.attempt_cgroup_path,
        "attempt_cgroup_identity_sha256": request.attempt_cgroup_identity_sha256,
        "runner_evidence_bindings_sha256": (
            request.runner_evidence_bindings_sha256
        ),
        "exact_budget_profile_sha256": request.exact_budget_profile_sha256,
        "protocol_run_spec_sha256": request.protocol_run_spec_sha256,
        "method_id": request.method_id,
        "worker_spec_sha256": request.worker_spec_sha256,
        "input_artifact_sha256": request.input_artifact_sha256,
        "cpu_affinity": list(request.cpu_affinity),
        "thread_environment": dict(request.thread_environment),
        "network_policy_manifest_sha256": (
            request.network_policy_manifest_sha256
        ),
        "controller_uid": request.controller_uid,
        "worker_uid": request.worker_uid,
        "worker_gid": request.worker_gid,
        "privilege_policy": request.privilege_policy,
        "allowed_mechanisms": list(request.allowed_mechanisms),
    }


def pre_exec_bootstrap_request_sha256(request: PreExecBootstrapRequest) -> str:
    return _record_sha256(pre_exec_bootstrap_request_record(request))


@dataclass(frozen=True, slots=True)
class PreExecWorkerIdentity:
    pid: int
    pidfd_identity_sha256: str
    process_identity_sha256: str
    process_starttime_ticks: int
    thread_group_id: int
    thread_ids: tuple[int, ...]
    mechanism: str
    bootstrap_request_sha256: str
    cgroup_path: str
    created_in_leaf: bool
    pre_exec_gate: bool

    def __post_init__(self) -> None:
        _positive("worker PID", self.pid)
        for name in (
            "pidfd_identity_sha256",
            "process_identity_sha256",
            "bootstrap_request_sha256",
        ):
            _sha256(name, getattr(self, name))
        _positive("worker process starttime", self.process_starttime_ticks)
        if self.thread_group_id != self.pid:
            raise A2LinuxRunnerError("worker thread-group ID differs from PID")
        if self.thread_ids != (self.pid,):
            raise A2LinuxRunnerError("pre-exec worker is not exactly one thread")
        if self.mechanism not in TRUSTED_BOOTSTRAP_MECHANISMS:
            raise A2LinuxRunnerError("worker bootstrap mechanism is not trusted")
        _canonical_absolute_path("worker cgroup_path", self.cgroup_path)
        if self.created_in_leaf is not True or self.pre_exec_gate is not True:
            raise A2LinuxRunnerError(
                "worker was not created in-leaf behind a pre-exec gate"
            )


def pre_exec_worker_identity_record(
    identity: PreExecWorkerIdentity,
) -> dict[str, object]:
    return {
        "pid": identity.pid,
        "pidfd_identity_sha256": identity.pidfd_identity_sha256,
        "process_identity_sha256": identity.process_identity_sha256,
        "process_starttime_ticks": identity.process_starttime_ticks,
        "thread_group_id": identity.thread_group_id,
        "thread_ids": list(identity.thread_ids),
        "mechanism": identity.mechanism,
        "bootstrap_request_sha256": identity.bootstrap_request_sha256,
        "cgroup_path": identity.cgroup_path,
        "created_in_leaf": identity.created_in_leaf,
        "pre_exec_gate": identity.pre_exec_gate,
    }


def pre_exec_worker_identity_sha256(identity: PreExecWorkerIdentity) -> str:
    return _record_sha256(pre_exec_worker_identity_record(identity))


@dataclass(frozen=True, slots=True)
class WorkerControlSnapshot:
    worker_identity_sha256: str
    pid: int
    pidfd_identity_sha256: str
    process_identity_sha256: str
    process_starttime_ticks: int
    thread_group_id: int
    thread_ids: tuple[int, ...]
    cgroup_path: str
    descendant_process_ids: tuple[int, ...]
    cpu_affinity: tuple[int, ...]
    thread_environment: tuple[tuple[str, str], ...]
    network_policy_manifest_sha256: str
    controller_uid: int
    worker_uid: int
    worker_gid: int
    effective_capabilities: tuple[str, ...]
    has_cgroupfs_mount: bool
    open_cgroup_control_fds: int
    may_write_cgroupfs: bool
    pidfd_alive: bool
    phase: str

    def __post_init__(self) -> None:
        for name in (
            "worker_identity_sha256",
            "pidfd_identity_sha256",
            "process_identity_sha256",
            "network_policy_manifest_sha256",
        ):
            _sha256(name, getattr(self, name))
        _positive("control snapshot PID", self.pid)
        _positive("control snapshot process starttime", self.process_starttime_ticks)
        _positive("control snapshot thread-group ID", self.thread_group_id)
        for name, values in (
            ("thread_ids", self.thread_ids),
            ("descendant_process_ids", self.descendant_process_ids),
            ("cpu_affinity", self.cpu_affinity),
        ):
            if not isinstance(values, tuple) or values != tuple(sorted(set(values))):
                raise A2LinuxRunnerError(f"control snapshot {name} is not canonical")
            for value in values:
                _positive(f"control snapshot {name}", value)
        _canonical_absolute_path("control snapshot cgroup path", self.cgroup_path)
        _canonical_string_pairs(
            "control snapshot thread environment", self.thread_environment
        )
        for name in ("controller_uid", "worker_uid", "worker_gid"):
            _nonnegative(name, getattr(self, name))
        if (
            not isinstance(self.effective_capabilities, tuple)
            or self.effective_capabilities
            != tuple(sorted(set(self.effective_capabilities)))
        ):
            raise A2LinuxRunnerError("effective capabilities are not canonical")
        for capability in self.effective_capabilities:
            _identifier("effective capability", capability)
        for name in (
            "has_cgroupfs_mount",
            "may_write_cgroupfs",
            "pidfd_alive",
        ):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be bool")
        _nonnegative("open_cgroup_control_fds", self.open_cgroup_control_fds)
        if self.phase not in {"pre-exec", "running"}:
            raise A2LinuxRunnerError("worker control phase is invalid")


def worker_control_snapshot_record(
    snapshot: WorkerControlSnapshot,
) -> dict[str, object]:
    return {
        "worker_identity_sha256": snapshot.worker_identity_sha256,
        "pid": snapshot.pid,
        "pidfd_identity_sha256": snapshot.pidfd_identity_sha256,
        "process_identity_sha256": snapshot.process_identity_sha256,
        "process_starttime_ticks": snapshot.process_starttime_ticks,
        "thread_group_id": snapshot.thread_group_id,
        "thread_ids": list(snapshot.thread_ids),
        "cgroup_path": snapshot.cgroup_path,
        "descendant_process_ids": list(snapshot.descendant_process_ids),
        "cpu_affinity": list(snapshot.cpu_affinity),
        "thread_environment": dict(snapshot.thread_environment),
        "network_policy_manifest_sha256": (
            snapshot.network_policy_manifest_sha256
        ),
        "controller_uid": snapshot.controller_uid,
        "worker_uid": snapshot.worker_uid,
        "worker_gid": snapshot.worker_gid,
        "effective_capabilities": list(snapshot.effective_capabilities),
        "has_cgroupfs_mount": snapshot.has_cgroupfs_mount,
        "open_cgroup_control_fds": snapshot.open_cgroup_control_fds,
        "may_write_cgroupfs": snapshot.may_write_cgroupfs,
        "pidfd_alive": snapshot.pidfd_alive,
        "phase": snapshot.phase,
    }


def worker_control_snapshot_sha256(snapshot: WorkerControlSnapshot) -> str:
    return _record_sha256(worker_control_snapshot_record(snapshot))


@dataclass(frozen=True, slots=True)
class WorkerTerminationReport:
    worker_identity_sha256: str
    pid: int
    pidfd_identity_sha256: str
    process_starttime_ticks: int
    exit_code: int | None
    term_signal: int | None
    waitid_code: str
    wait_status_sha256: str
    termination_evidence_sha256: str
    reaped: bool

    def __post_init__(self) -> None:
        for name in (
            "worker_identity_sha256",
            "pidfd_identity_sha256",
            "wait_status_sha256",
            "termination_evidence_sha256",
        ):
            _sha256(name, getattr(self, name))
        _positive("termination PID", self.pid)
        _positive("termination process starttime", self.process_starttime_ticks)
        if (self.exit_code is None) == (self.term_signal is None):
            raise A2LinuxRunnerError(
                "termination report must contain exactly one exit result"
            )
        if self.exit_code is not None:
            _nonnegative("worker exit code", self.exit_code)
            if self.exit_code > 255 or self.waitid_code != "CLD_EXITED":
                raise A2LinuxRunnerError("worker exit report is inconsistent")
        if self.term_signal is not None:
            _positive("worker termination signal", self.term_signal)
            if self.term_signal > 64 or self.waitid_code not in {
                "CLD_KILLED",
                "CLD_DUMPED",
            }:
                raise A2LinuxRunnerError("worker signal report is inconsistent")
        if self.reaped is not True:
            raise A2LinuxRunnerError("worker termination was not reaped via pidfd")


def worker_termination_report_record(
    report: WorkerTerminationReport,
) -> dict[str, object]:
    return {
        "worker_identity_sha256": report.worker_identity_sha256,
        "pid": report.pid,
        "pidfd_identity_sha256": report.pidfd_identity_sha256,
        "process_starttime_ticks": report.process_starttime_ticks,
        "exit_code": report.exit_code,
        "term_signal": report.term_signal,
        "waitid_code": report.waitid_code,
        "wait_status_sha256": report.wait_status_sha256,
        "termination_evidence_sha256": report.termination_evidence_sha256,
        "reaped": report.reaped,
    }


def worker_termination_report_sha256(report: WorkerTerminationReport) -> str:
    return _record_sha256(worker_termination_report_record(report))


class TrustedPreExecBootstrap(Protocol):
    """Privileged narrow bootstrap; it has no existing-PID or argv API."""

    def create_pre_exec_worker(
        self, request: PreExecBootstrapRequest
    ) -> PreExecWorkerIdentity: ...

    def inspect_worker(
        self, identity: PreExecWorkerIdentity
    ) -> WorkerControlSnapshot: ...

    def release_pre_exec_worker(self, identity: PreExecWorkerIdentity) -> None: ...

    def poll_termination(
        self, identity: PreExecWorkerIdentity
    ) -> WorkerTerminationReport | None: ...

    def kill_via_pidfd(self, identity: PreExecWorkerIdentity) -> None: ...


@dataclass(frozen=True, slots=True)
class MemoryEventsSnapshot:
    max: int
    oom: int
    oom_kill: int
    extras: tuple[tuple[str, int], ...] = ()

    def __post_init__(self) -> None:
        for name in ("max", "oom", "oom_kill"):
            _nonnegative(f"memory.events.local {name}", getattr(self, name))
        if not isinstance(self.extras, tuple) or self.extras != tuple(
            sorted(self.extras)
        ):
            raise A2LinuxRunnerError("memory.events.local extras are not canonical")
        keys: list[str] = []
        for key, value in self.extras:
            if _COUNTER_KEY_PATTERN.fullmatch(key) is None:
                raise A2LinuxRunnerError("memory.events.local extra key is invalid")
            if key in {"max", "oom", "oom_kill"}:
                raise A2LinuxRunnerError("memory.events.local extra duplicates a key")
            _nonnegative(f"memory.events.local {key}", value)
            keys.append(key)
        if len(keys) != len(set(keys)):
            raise A2LinuxRunnerError("memory.events.local extras contain duplicates")


def parse_memory_events_local(text: str) -> MemoryEventsSnapshot:
    counters = _parse_counter_map("memory.events.local", text)
    required = {"max", "oom", "oom_kill"}
    if not required.issubset(counters):
        raise A2LinuxRunnerError("memory.events.local lacks required counters")
    return MemoryEventsSnapshot(
        max=counters["max"],
        oom=counters["oom"],
        oom_kill=counters["oom_kill"],
        extras=tuple(sorted((key, value) for key, value in counters.items() if key not in required)),
    )


def memory_events_snapshot_record(
    snapshot: MemoryEventsSnapshot,
) -> dict[str, int]:
    return {
        "max": snapshot.max,
        "oom": snapshot.oom,
        "oom_kill": snapshot.oom_kill,
        **dict(snapshot.extras),
    }


def memory_events_snapshot_sha256(snapshot: MemoryEventsSnapshot) -> str:
    return _record_sha256(memory_events_snapshot_record(snapshot))


@dataclass(frozen=True, slots=True)
class CgroupEventsSnapshot:
    populated: bool
    frozen: bool
    extras: tuple[tuple[str, int], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.populated, bool) or not isinstance(self.frozen, bool):
            raise TypeError("cgroup event flags must be bool")
        if not isinstance(self.extras, tuple) or self.extras != tuple(
            sorted(self.extras)
        ):
            raise A2LinuxRunnerError("cgroup.events extras are not canonical")
        for key, value in self.extras:
            if key in {"populated", "frozen"}:
                raise A2LinuxRunnerError("cgroup.events extra duplicates a key")
            _nonnegative(f"cgroup.events {key}", value)


def parse_cgroup_events(text: str) -> CgroupEventsSnapshot:
    counters = _parse_counter_map("cgroup.events", text)
    if not {"populated", "frozen"}.issubset(counters):
        raise A2LinuxRunnerError("cgroup.events lacks populated or frozen")
    if counters["populated"] not in {0, 1} or counters["frozen"] not in {0, 1}:
        raise A2LinuxRunnerError("cgroup event flags must be zero or one")
    return CgroupEventsSnapshot(
        populated=bool(counters["populated"]),
        frozen=bool(counters["frozen"]),
        extras=tuple(
            sorted(
                (key, value)
                for key, value in counters.items()
                if key not in {"populated", "frozen"}
            )
        ),
    )


def cgroup_events_snapshot_record(
    snapshot: CgroupEventsSnapshot,
) -> dict[str, object]:
    return {
        "populated": snapshot.populated,
        "frozen": snapshot.frozen,
        **dict(snapshot.extras),
    }


def cgroup_events_snapshot_sha256(snapshot: CgroupEventsSnapshot) -> str:
    return _record_sha256(cgroup_events_snapshot_record(snapshot))


def continuous_cap_decision_record(
    decision: ContinuousCapDecision | None,
) -> dict[str, object]:
    if decision is None:
        return {"decision": None}
    return {
        "stop_code": decision.stop_code,
        "primary_dimension": decision.primary_dimension,
        "exceeded_dimensions": list(decision.exceeded_dimensions),
    }


def continuous_cap_decision_sha256(
    decision: ContinuousCapDecision | None,
) -> str:
    return _record_sha256(continuous_cap_decision_record(decision))


def runner_observation_record(observation: RunnerObservation) -> dict[str, object]:
    return {
        "wall_time_ns": observation.wall_time_ns,
        "core_time_ns": observation.core_time_ns,
        "peak_RSS_bytes": observation.peak_RSS_bytes,
        "cap_decision": continuous_cap_decision_record(observation.cap_decision),
    }


def runner_observation_sha256(observation: RunnerObservation) -> str:
    return _record_sha256(runner_observation_record(observation))


HARDENED_RUNNER_STATES = (
    "broken",
    "cleaned",
    "new",
    "prepared",
    "running",
    "stopping",
    "terminated",
)
HARDENED_EVENT_STATES = {
    "parent-validated": "new",
    "cgroup-prepared": "prepared",
    "bootstrap-created": "prepared",
    "worker-released": "running",
    "watchdog-started": "running",
    "sample": "running",
    "cap-observed": "stopping",
    "control-invariant-violation": "stopping",
    "exit-observed": "stopping",
    "kill-requested": "stopping",
    "cgroup-drained": "stopping",
    "final-accounting": "stopping",
    "final-cap-observed": "stopping",
    "termination-classified": "terminated",
    "cgroup-cleaned": "cleaned",
    "runner-broken": "broken",
}
HARDENED_EVENT_DETAIL_KEYS = {
    "parent-validated": ("probe_sha256",),
    "cgroup-prepared": ("configuration_sha256",),
    "bootstrap-created": (
        "bootstrap_request_sha256",
        "control_snapshot_sha256",
        "initial_observation_sha256",
        "worker_identity_sha256",
    ),
    "worker-released": (
        "control_snapshot_sha256",
        "worker_identity_sha256",
    ),
    "watchdog-started": (
        "maximum_lateness_ns",
        "monitor_interval_ns",
    ),
    "sample": ("control_snapshot_sha256", "observation_sha256"),
    "cap-observed": ("cap_decision_sha256", "phase"),
    "control-invariant-violation": (
        "control_snapshot_sha256",
        "violation_code",
    ),
    "exit-observed": ("exit_source", "termination_report_sha256"),
    "kill-requested": ("reason_code",),
    "cgroup-drained": ("drain_poll_count",),
    "final-accounting": (
        "cap_decision_sha256",
        "cgroup_events_sha256",
        "memory_events_sha256",
        "observation_sha256",
    ),
    "final-cap-observed": ("cap_decision_sha256",),
    "termination-classified": (
        "classification",
        "outcome_code",
        "terminal_outcome_sha256",
        "termination_report_sha256",
    ),
    "cgroup-cleaned": ("attempt_path_sha256",),
    "runner-broken": ("failure_code",),
}
_HARDENED_SUCCESSORS = {
    "parent-validated": {"cgroup-prepared", "runner-broken"},
    "cgroup-prepared": {"bootstrap-created", "runner-broken"},
    "bootstrap-created": {
        "cap-observed",
        "control-invariant-violation",
        "runner-broken",
        "worker-released",
    },
    "worker-released": {
        "control-invariant-violation",
        "runner-broken",
        "watchdog-started",
    },
    "watchdog-started": {
        "cap-observed",
        "control-invariant-violation",
        "exit-observed",
        "kill-requested",
        "runner-broken",
        "sample",
    },
    "sample": {
        "cap-observed",
        "control-invariant-violation",
        "exit-observed",
        "kill-requested",
        "runner-broken",
        "sample",
    },
    "cap-observed": {"kill-requested", "runner-broken"},
    "control-invariant-violation": {"kill-requested", "runner-broken"},
    "exit-observed": {"cgroup-drained", "runner-broken"},
    "kill-requested": {"cgroup-drained", "runner-broken"},
    "cgroup-drained": {"final-accounting", "runner-broken"},
    "final-accounting": {
        "final-cap-observed",
        "runner-broken",
        "termination-classified",
    },
    "final-cap-observed": {"runner-broken", "termination-classified"},
    "termination-classified": {"cgroup-cleaned", "runner-broken"},
    "cgroup-cleaned": set(),
    "runner-broken": set(),
}


def _validate_event_details(
    event_kind: str,
    details: tuple[tuple[str, str | int], ...],
) -> None:
    if not isinstance(details, tuple) or details != tuple(sorted(details)):
        raise A2LinuxRunnerError("lifecycle event details are not canonical")
    expected_keys = HARDENED_EVENT_DETAIL_KEYS[event_kind]
    if tuple(key for key, _ in details) != expected_keys:
        raise A2LinuxRunnerError("lifecycle event detail schema differs")
    for key, value in details:
        if key.endswith("_sha256"):
            _sha256(f"lifecycle detail {key}", value)
        elif key.endswith("_ns") or key.endswith("_count"):
            _nonnegative(f"lifecycle detail {key}", value)
        else:
            _identifier(f"lifecycle detail {key}", value)
    detail_map = dict(details)
    if event_kind == "cap-observed" and detail_map["phase"] not in {
        "initial",
        "watchdog",
    }:
        raise A2LinuxRunnerError("cap-observed phase is invalid")
    if event_kind == "termination-classified":
        if detail_map["classification"] not in TERMINATION_CLASSIFICATIONS:
            raise A2LinuxRunnerError("termination classification is invalid")
        if detail_map["outcome_code"] not in TERMINAL_OUTCOME_CODES:
            raise A2LinuxRunnerError("terminal outcome code is invalid")


@dataclass(frozen=True, slots=True)
class LifecycleEvent:
    attempt_id: str
    runner_evidence_bindings_sha256: str
    exact_budget_profile_sha256: str
    sequence: int
    event_kind: str
    state: str
    monotonic_ns: int
    core_time_ns: int
    memory_peak_bytes: int
    details: tuple[tuple[str, str | int], ...]
    detail_sha256: str
    prior_event_sha256: str | None

    def __post_init__(self) -> None:
        validate_attempt_id(self.attempt_id)
        _sha256(
            "event runner_evidence_bindings_sha256",
            self.runner_evidence_bindings_sha256,
        )
        _sha256(
            "event exact_budget_profile_sha256",
            self.exact_budget_profile_sha256,
        )
        _nonnegative("event sequence", self.sequence)
        if self.event_kind not in HARDENED_EVENT_STATES:
            raise A2LinuxRunnerError("lifecycle event kind is invalid")
        if self.state != HARDENED_EVENT_STATES[self.event_kind]:
            raise A2LinuxRunnerError("lifecycle event kind/state pair is invalid")
        for name in ("monotonic_ns", "core_time_ns", "memory_peak_bytes"):
            _nonnegative(name, getattr(self, name))
        _validate_event_details(self.event_kind, self.details)
        _sha256("event detail_sha256", self.detail_sha256)
        if self.detail_sha256 != _detail_sha256(dict(self.details)):
            raise A2LinuxRunnerError("lifecycle event detail digest mismatch")
        if self.prior_event_sha256 is None:
            if self.sequence != 0:
                raise A2LinuxRunnerError("later lifecycle event lacks predecessor")
        else:
            _sha256("event predecessor", self.prior_event_sha256)
            if self.sequence == 0:
                raise A2LinuxRunnerError("first lifecycle event names predecessor")


def lifecycle_event_record(event: LifecycleEvent) -> dict[str, object]:
    if not isinstance(event, LifecycleEvent):
        raise TypeError("event must be a hardened LifecycleEvent")
    return {
        "attempt_id": event.attempt_id,
        "runner_evidence_bindings_sha256": (
            event.runner_evidence_bindings_sha256
        ),
        "exact_budget_profile_sha256": event.exact_budget_profile_sha256,
        "sequence": event.sequence,
        "event_kind": event.event_kind,
        "state": event.state,
        "monotonic_ns": event.monotonic_ns,
        "core_time_ns": event.core_time_ns,
        "memory_peak_bytes": event.memory_peak_bytes,
        "details": dict(event.details),
        "detail_sha256": event.detail_sha256,
        "prior_event_sha256": event.prior_event_sha256,
    }


def lifecycle_event_sha256(event: LifecycleEvent) -> str:
    return _record_sha256(lifecycle_event_record(event))


@dataclass(frozen=True, slots=True)
class RunnerTerminalOutcome:
    attempt_id: str
    classification: str
    outcome_code: str
    final_observation: RunnerObservation
    final_memory_events: MemoryEventsSnapshot
    final_cgroup_events: CgroupEventsSnapshot
    termination_report: WorkerTerminationReport
    cap_decision: ContinuousCapDecision | None
    kill_reason_code: str | None

    def __post_init__(self) -> None:
        validate_attempt_id(self.attempt_id)
        if self.classification not in TERMINATION_CLASSIFICATIONS:
            raise A2LinuxRunnerError("terminal classification is invalid")
        if self.outcome_code not in TERMINAL_OUTCOME_CODES:
            raise A2LinuxRunnerError("terminal outcome code is invalid")
        if not isinstance(self.final_observation, RunnerObservation):
            raise TypeError("final_observation must be RunnerObservation")
        if not isinstance(self.final_memory_events, MemoryEventsSnapshot):
            raise TypeError("final_memory_events must be MemoryEventsSnapshot")
        if not isinstance(self.final_cgroup_events, CgroupEventsSnapshot):
            raise TypeError("final_cgroup_events must be CgroupEventsSnapshot")
        if self.final_cgroup_events.populated:
            raise A2LinuxRunnerError("terminal cgroup remains populated")
        if not isinstance(self.termination_report, WorkerTerminationReport):
            raise TypeError("termination_report must be WorkerTerminationReport")
        report = self.termination_report
        if self.classification == "clean-exit" and report.exit_code != 0:
            raise A2LinuxRunnerError(
                "clean-exit classification lacks a zero exit report"
            )
        if self.classification == "nonzero-exit" and (
            report.exit_code is None or report.exit_code == 0
        ):
            raise A2LinuxRunnerError(
                "nonzero-exit classification lacks a nonzero exit report"
            )
        if self.classification == "signal" and report.term_signal is None:
            raise A2LinuxRunnerError(
                "signal classification lacks a signal termination report"
            )
        if self.classification == "oom-kill" and (
            report.term_signal != 9 or self.final_memory_events.oom_kill == 0
        ):
            raise A2LinuxRunnerError(
                "OOM classification lacks SIGKILL and memory-event evidence"
            )
        if self.cap_decision != self.final_observation.cap_decision:
            raise A2LinuxRunnerError("terminal cap decision differs from observation")
        if self.kill_reason_code is not None:
            _identifier("kill_reason_code", self.kill_reason_code)


def runner_terminal_outcome_record(
    outcome: RunnerTerminalOutcome,
) -> dict[str, object]:
    return {
        "attempt_id": outcome.attempt_id,
        "classification": outcome.classification,
        "outcome_code": outcome.outcome_code,
        "final_observation": runner_observation_record(outcome.final_observation),
        "final_memory_events": memory_events_snapshot_record(
            outcome.final_memory_events
        ),
        "final_cgroup_events": cgroup_events_snapshot_record(
            outcome.final_cgroup_events
        ),
        "termination_report": worker_termination_report_record(
            outcome.termination_report
        ),
        "cap_decision": continuous_cap_decision_record(outcome.cap_decision),
        "kill_reason_code": outcome.kill_reason_code,
    }


def runner_terminal_outcome_sha256(outcome: RunnerTerminalOutcome) -> str:
    return _record_sha256(runner_terminal_outcome_record(outcome))


@dataclass(frozen=True, slots=True)
class RunnerLifecycleLedger:
    attempt_id: str
    evidence_bindings: RunnerEvidenceBindings
    caps: BudgetCaps
    final_state: str
    events: tuple[LifecycleEvent, ...]
    event_chain_head_sha256: str | None
    terminal_outcome_sha256: str | None
    version: int = HARDENED_VERSION
    schema: str = HARDENED_LIFECYCLE_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != HARDENED_LIFECYCLE_SCHEMA:
            raise A2LinuxRunnerError("unsupported hardened lifecycle schema")
        if self.version != HARDENED_VERSION:
            raise A2LinuxRunnerError("unsupported hardened lifecycle version")
        validate_attempt_id(self.attempt_id)
        if not isinstance(self.evidence_bindings, RunnerEvidenceBindings):
            raise TypeError("evidence_bindings must be RunnerEvidenceBindings")
        if not isinstance(self.caps, BudgetCaps):
            raise TypeError("caps must be BudgetCaps")
        if (
            exact_budget_profile_sha256(self.caps)
            != self.evidence_bindings.exact_budget_profile_sha256
        ):
            raise A2LinuxRunnerError("lifecycle cap-vector transplant")
        if self.final_state not in HARDENED_RUNNER_STATES:
            raise A2LinuxRunnerError("lifecycle final state is invalid")
        if not isinstance(self.events, tuple):
            raise TypeError("lifecycle events must be a tuple")
        binding_digest = runner_evidence_bindings_sha256(self.evidence_bindings)
        prior: str | None = None
        prior_kind: str | None = None
        prior_monotonic = 0
        prior_core = 0
        prior_memory = 0
        for sequence, event in enumerate(self.events):
            if not isinstance(event, LifecycleEvent):
                raise TypeError("lifecycle contains a non-event")
            if event.attempt_id != self.attempt_id:
                raise A2LinuxRunnerError("lifecycle event attempt transplant")
            if event.runner_evidence_bindings_sha256 != binding_digest:
                raise A2LinuxRunnerError("lifecycle event evidence transplant")
            if (
                event.exact_budget_profile_sha256
                != self.evidence_bindings.exact_budget_profile_sha256
            ):
                raise A2LinuxRunnerError("lifecycle event cap transplant")
            if event.sequence != sequence or event.prior_event_sha256 != prior:
                raise A2LinuxRunnerError("lifecycle event hash chain is broken")
            if prior_kind is None:
                if event.event_kind != "parent-validated":
                    raise A2LinuxRunnerError("lifecycle does not begin with parent validation")
            elif event.event_kind not in _HARDENED_SUCCESSORS[prior_kind]:
                raise A2LinuxRunnerError("lifecycle event-kind DFA is invalid")
            if (
                event.monotonic_ns < prior_monotonic
                or event.core_time_ns < prior_core
                or event.memory_peak_bytes < prior_memory
            ):
                raise A2LinuxRunnerError("lifecycle counters moved backwards")
            prior = lifecycle_event_sha256(event)
            prior_kind = event.event_kind
            prior_monotonic = event.monotonic_ns
            prior_core = event.core_time_ns
            prior_memory = event.memory_peak_bytes
        if self.event_chain_head_sha256 != prior:
            raise A2LinuxRunnerError("lifecycle event-chain head differs")
        observed_final = "new" if not self.events else self.events[-1].state
        if self.final_state != observed_final:
            raise A2LinuxRunnerError("lifecycle final state differs")
        if self.final_state in {"terminated", "cleaned"}:
            _sha256("terminal_outcome_sha256", self.terminal_outcome_sha256)
        elif self.terminal_outcome_sha256 is not None:
            raise A2LinuxRunnerError("nonterminal lifecycle names an outcome")


def lifecycle_ledger_record(ledger: RunnerLifecycleLedger) -> dict[str, object]:
    if not isinstance(ledger, RunnerLifecycleLedger):
        raise TypeError("ledger must be a hardened RunnerLifecycleLedger")
    return {
        "schema": ledger.schema,
        "version": ledger.version,
        "attempt_id": ledger.attempt_id,
        "evidence_bindings": runner_evidence_bindings_record(
            ledger.evidence_bindings
        ),
        "caps": exact_budget_profile_record(ledger.caps),
        "final_state": ledger.final_state,
        "events": [lifecycle_event_record(event) for event in ledger.events],
        "event_chain_head_sha256": ledger.event_chain_head_sha256,
        "terminal_outcome_sha256": ledger.terminal_outcome_sha256,
    }


def encode_lifecycle_ledger_bytes(ledger: RunnerLifecycleLedger) -> bytes:
    return _canonical_json_bytes(lifecycle_ledger_record(ledger))


def lifecycle_ledger_sha256(ledger: RunnerLifecycleLedger) -> str:
    return hashlib.sha256(encode_lifecycle_ledger_bytes(ledger)).hexdigest()


@dataclass(frozen=True, slots=True)
class A2AttemptReceipt:
    attempt_id: str
    method_id: str
    protocol_run_spec_sha256: str
    runner_evidence_bindings_sha256: str
    exact_budget_profile_sha256: str
    lifecycle_ledger_sha256: str
    terminal_outcome_sha256: str
    budget_ledger_sha256: str
    budget_final_snapshot_sha256: str
    outcome_code: str
    budget_stop_code: str
    confirmatory_eligible: bool
    ineligibility_reasons: tuple[str, ...]
    schema: str = "waferqeq.a2-combined-attempt-receipt-v1"
    version: int = 1

    def __post_init__(self) -> None:
        validate_attempt_id(self.attempt_id)
        _identifier("receipt method_id", self.method_id)
        for name in (
            "protocol_run_spec_sha256",
            "runner_evidence_bindings_sha256",
            "exact_budget_profile_sha256",
            "lifecycle_ledger_sha256",
            "terminal_outcome_sha256",
            "budget_ledger_sha256",
            "budget_final_snapshot_sha256",
        ):
            _sha256(name, getattr(self, name))
        if self.outcome_code not in TERMINAL_OUTCOME_CODES:
            raise A2LinuxRunnerError("receipt outcome code is invalid")
        _identifier("receipt budget_stop_code", self.budget_stop_code)
        if self.confirmatory_eligible is not False:
            raise A2LinuxRunnerError(
                "runner receipts cannot be confirmatory without opaque external "
                "authorization"
            )
        if (
            not isinstance(self.ineligibility_reasons, tuple)
            or self.ineligibility_reasons
            != tuple(sorted(set(self.ineligibility_reasons)))
        ):
            raise A2LinuxRunnerError("receipt ineligibility reasons are not canonical")
        if "opaque-external-authorization-unavailable" not in set(
            self.ineligibility_reasons
        ):
            raise A2LinuxRunnerError(
                "runner receipt must retain the unavailable-authorization reason"
            )


def a2_attempt_receipt_record(receipt: A2AttemptReceipt) -> dict[str, object]:
    return {
        "schema": receipt.schema,
        "version": receipt.version,
        "attempt_id": receipt.attempt_id,
        "method_id": receipt.method_id,
        "protocol_run_spec_sha256": receipt.protocol_run_spec_sha256,
        "runner_evidence_bindings_sha256": (
            receipt.runner_evidence_bindings_sha256
        ),
        "exact_budget_profile_sha256": receipt.exact_budget_profile_sha256,
        "lifecycle_ledger_sha256": receipt.lifecycle_ledger_sha256,
        "terminal_outcome_sha256": receipt.terminal_outcome_sha256,
        "budget_ledger_sha256": receipt.budget_ledger_sha256,
        "budget_final_snapshot_sha256": receipt.budget_final_snapshot_sha256,
        "outcome_code": receipt.outcome_code,
        "budget_stop_code": receipt.budget_stop_code,
        "confirmatory_eligible": receipt.confirmatory_eligible,
        "ineligibility_reasons": list(receipt.ineligibility_reasons),
    }


def encode_a2_attempt_receipt_bytes(receipt: A2AttemptReceipt) -> bytes:
    return _canonical_json_bytes(a2_attempt_receipt_record(receipt))


def a2_attempt_receipt_sha256(receipt: A2AttemptReceipt) -> str:
    return hashlib.sha256(encode_a2_attempt_receipt_bytes(receipt)).hexdigest()


def validate_budget_ledger_for_runner_receipt(
    *,
    ledger: BudgetLedger,
    caps: BudgetCaps,
    attempt_id: str,
    method_id: str,
) -> None:
    """Replay every admitted discrete event and independently enforce caps.

    ``BudgetLedger`` is a serializable record, not an authorization object.
    This validator therefore trusts none of its derived fields.  A raw
    discrete ``work-cap`` claim remains unverifiable because the rejected
    operation is intentionally absent from the v1 ledger; such a claim needs
    a future opaque, cap-bound accountant terminal receipt.
    """

    if not isinstance(ledger, BudgetLedger):
        raise TypeError("ledger must be BudgetLedger")
    if not isinstance(caps, BudgetCaps):
        raise TypeError("caps must be BudgetCaps")
    validate_attempt_id(attempt_id)
    _identifier("budget receipt method_id", method_id)
    if ledger.attempt_id != attempt_id:
        raise A2LinuxRunnerError("budget ledger attempt transplant")
    if ledger.method_id != method_id:
        raise A2LinuxRunnerError("budget ledger method transplant")
    if ledger.profile_id != caps.profile_id:
        raise A2LinuxRunnerError("budget ledger profile transplant")

    admitted = {name: 0 for name in WORK_DIMENSIONS}
    prior_continuous = {
        "core_time_ns": 0,
        "wall_time_ns": 0,
        "peak_RSS_bytes": 0,
    }
    final_snapshot = ledger.final_snapshot
    prior_digest: str | None = None
    tree_identities: set[str] = set()
    complete_schedule_identities: set[str] = set()
    for sequence, event in enumerate(ledger.events):
        if not isinstance(event, BudgetEvent):
            raise A2LinuxRunnerError("budget ledger contains a non-event")
        if event.sequence != sequence or event.prior_event_sha256 != prior_digest:
            raise A2LinuxRunnerError("budget event chain is inconsistent")
        if event.event_kind not in WORK_DIMENSIONS:
            raise A2LinuxRunnerError("budget event kind is not a work dimension")
        if event.event_kind != "persistent_state_bytes" and event.amount != 1:
            raise A2LinuxRunnerError(
                "cumulative budget event amount must be exactly one"
            )
        identity_required = event.event_kind in {
            "tree_candidates",
            "complete_schedule_candidates",
            "solver_queries",
        }
        if identity_required != (event.identity_sha256 is not None):
            raise A2LinuxRunnerError("budget event identity semantics differ")
        if event.event_kind == "tree_candidates":
            assert event.identity_sha256 is not None
            if event.identity_sha256 in tree_identities:
                raise A2LinuxRunnerError("tree candidate identity was charged twice")
            tree_identities.add(event.identity_sha256)
        if event.event_kind == "complete_schedule_candidates":
            assert event.identity_sha256 is not None
            complete_schedule_identities.add(event.identity_sha256)

        for dimension in CONTINUOUS_CAP_PRIORITY:
            observed = getattr(event.snapshot, dimension)
            if observed < prior_continuous[dimension]:
                raise A2LinuxRunnerError(
                    "budget event continuous counters moved backwards"
                )
            if observed > getattr(final_snapshot, dimension):
                raise A2LinuxRunnerError(
                    "budget event continuous counter exceeds final snapshot"
                )
            if observed >= getattr(caps, dimension):
                raise A2LinuxRunnerError(
                    "budget event was admitted after a continuous cap"
                )
            prior_continuous[dimension] = observed

        dimension = event.event_kind
        proposed = admitted[dimension] + event.amount
        if proposed > getattr(caps, dimension):
            raise A2LinuxRunnerError("budget event exceeds the exact cap vector")
        admitted[dimension] = proposed
        for work_dimension in WORK_DIMENSIONS:
            if getattr(event.snapshot, work_dimension) != admitted[work_dimension]:
                raise A2LinuxRunnerError(
                    "budget event snapshot does not replay from admitted events"
                )
        prior_digest = budget_event_sha256(event)

    if ledger.event_chain_head_sha256 != prior_digest:
        raise A2LinuxRunnerError("budget event-chain head differs")
    for dimension in WORK_DIMENSIONS:
        observed = getattr(final_snapshot, dimension)
        if observed != admitted[dimension]:
            raise A2LinuxRunnerError(
                "budget final snapshot does not replay from admitted events"
            )
        if observed > getattr(caps, dimension):
            raise A2LinuxRunnerError("budget final snapshot exceeds a work cap")
    for dimension in CONTINUOUS_CAP_PRIORITY:
        if getattr(final_snapshot, dimension) < prior_continuous[dimension]:
            raise A2LinuxRunnerError(
                "budget final continuous counter moved behind its events"
            )
    if (
        ledger.verified_incumbent_sha256 is not None
        and ledger.verified_incumbent_sha256 not in complete_schedule_identities
    ):
        raise A2LinuxRunnerError(
            "verified incumbent lacks a charged complete-schedule event"
        )

    exceeded_set = {
        dimension
        for dimension in CONTINUOUS_CAP_PRIORITY
        if getattr(final_snapshot, dimension) >= getattr(caps, dimension)
    }
    exceeded = tuple(
        dimension for dimension in BUDGET_DIMENSIONS if dimension in exceeded_set
    )
    if ledger.stop_code == "completed":
        if exceeded:
            raise A2LinuxRunnerError(
                "completed budget ledger reaches a continuous cap"
            )
        return
    if ledger.stop_dimension in WORK_DIMENSIONS:
        raise A2LinuxRunnerError(
            "raw discrete work-cap lacks an opaque accountant terminal receipt"
        )
    if not exceeded:
        raise A2LinuxRunnerError("budget cap claim lacks a final threshold crossing")
    primary = next(
        dimension for dimension in CONTINUOUS_CAP_PRIORITY if dimension in exceeded_set
    )
    expected_code = (
        "memory-cap"
        if primary == "peak_RSS_bytes"
        else "wall-cap"
        if primary == "wall_time_ns"
        else "work-cap"
    )
    if (
        ledger.stop_code != expected_code
        or ledger.stop_dimension != primary
        or ledger.exceeded_dimensions != exceeded
    ):
        raise A2LinuxRunnerError(
            "budget cap arbitration differs from the exact final snapshot"
        )


def _parse_pid_membership(name: str, text: str) -> tuple[int, ...]:
    if not isinstance(text, str):
        raise TypeError(f"{name} must be text")
    if text == "":
        return ()
    try:
        text.encode("ascii")
    except UnicodeEncodeError as error:
        raise A2LinuxRunnerError(f"{name} must be ASCII") from error
    if not text.endswith("\n"):
        raise A2LinuxRunnerError(f"{name} must end in a newline")
    values = tuple(
        _canonical_decimal(name, line) for line in text[:-1].split("\n")
    )
    if values != tuple(sorted(set(values))) or any(value == 0 for value in values):
        raise A2LinuxRunnerError(f"{name} is not a canonical positive PID set")
    return values


def _configuration_identity_record(
    identities: tuple[tuple[str, CgroupNodeIdentity], ...],
) -> list[dict[str, object]]:
    return [
        {"path": path, **cgroup_node_identity_record(identity)}
        for path, identity in identities
    ]


class LocalLinuxCgroupFileSystem(_BaseLocalLinuxCgroupFileSystem):
    """Local adapter extension providing immutable inode/owner/mode evidence."""

    def node_identity(self, path: PurePosixPath) -> CgroupNodeIdentity:
        try:
            metadata = os.lstat(str(path))
        except OSError as error:
            raise A2LinuxRunnerError(
                f"cannot inspect cgroup node identity: {path}"
            ) from error
        if stat.S_ISLNK(metadata.st_mode):
            raise A2LinuxRunnerError(f"symlink forbidden in cgroup path {path}")
        kind = (
            "directory"
            if stat.S_ISDIR(metadata.st_mode)
            else "regular"
            if stat.S_ISREG(metadata.st_mode)
            else "invalid"
        )
        return CgroupNodeIdentity(
            device=metadata.st_dev,
            inode=metadata.st_ino,
            kind=kind,
            owner_uid=metadata.st_uid,
            owner_gid=metadata.st_gid,
            mode=stat.S_IMODE(metadata.st_mode),
        )


_ATTEMPT_REQUIRED_FILES = (
    "cgroup.events",
    "cgroup.kill",
    "cgroup.procs",
    "cgroup.threads",
    "cgroup.type",
    "cpu.stat",
    "cpuset.cpus",
    "cpuset.cpus.effective",
    "cpuset.mems",
    "cpuset.mems.effective",
    "memory.events.local",
    "memory.max",
    "memory.oom.group",
    "memory.peak",
    "pids.current",
    "pids.events",
    "pids.max",
    "pids.peak",
)
_PARENT_REQUIRED_FILES = (
    "cgroup.controllers",
    "cgroup.events",
    "cgroup.kill",
    "cgroup.procs",
    "cgroup.subtree_control",
    "cgroup.type",
    "cpuset.cpus.effective",
    "cpuset.mems.effective",
)


class LinuxCgroupRunner:
    """Activation-bound cgroup-v2 controller with an owned watchdog loop.

    Construction is pure except for validation of injected objects.  In
    particular, the activation/cap/run-spec closure is checked before the
    filesystem adapter is touched.  ``start_worker`` accepts content digests,
    never a PID, command line, callable, or import path.
    """

    def __init__(
        self,
        *,
        manifest: HardenedLinuxIsolationManifest,
        caps: BudgetCaps,
        attempt_id: str,
        filesystem: CgroupFileSystem,
        bootstrap: TrustedPreExecBootstrap,
        clock: ClockAdapter,
        authorization: SyntheticActivationValidation,
        protocol_run_spec_sha256: str,
        activation_bindings: Mapping[str, str],
        numeric_budget_profiles_sha256: str,
        expected_exact_budget_profile_sha256: str,
        budget_harness_source_sha256: str,
        max_drain_polls: int = 100,
        drain_poll_interval_ns: int = 1_000_000,
    ) -> None:
        self._evidence_bindings = require_runner_activation_bindings(
            manifest=manifest,
            caps=caps,
            authorization=authorization,
            protocol_run_spec_sha256=protocol_run_spec_sha256,
            activation_bindings=activation_bindings,
            numeric_budget_profiles_sha256=numeric_budget_profiles_sha256,
            expected_exact_budget_profile_sha256=(
                expected_exact_budget_profile_sha256
            ),
            budget_harness_source_sha256=budget_harness_source_sha256,
        )
        validate_attempt_id(attempt_id)
        _positive("max_drain_polls", max_drain_polls)
        _nonnegative("drain_poll_interval_ns", drain_poll_interval_ns)
        for adapter_name, adapter, methods in (
            (
                "filesystem",
                filesystem,
                (
                    "mount_type",
                    "lstat_kind",
                    "read_text",
                    "write_text",
                    "mkdir",
                    "rmdir",
                    "child_directories",
                    "node_identity",
                ),
            ),
            (
                "bootstrap",
                bootstrap,
                (
                    "create_pre_exec_worker",
                    "inspect_worker",
                    "release_pre_exec_worker",
                    "poll_termination",
                    "kill_via_pidfd",
                ),
            ),
            ("clock", clock, ("monotonic_ns", "sleep_ns")),
        ):
            for method in methods:
                if not callable(getattr(adapter, method, None)):
                    raise TypeError(f"{adapter_name} lacks callable {method}")
        self._manifest = manifest
        self._caps = caps
        self._attempt_id = attempt_id
        self._filesystem = filesystem
        self._bootstrap = bootstrap
        self._clock = clock
        self._max_drain_polls = max_drain_polls
        self._drain_poll_interval_ns = drain_poll_interval_ns
        self._root = PurePosixPath(manifest.cgroup_root)
        self._parent = PurePosixPath(manifest.delegated_parent)
        self._attempt_path = self._parent / f"a2-{attempt_id}"
        if not _is_descendant(self._attempt_path, self._parent):
            raise A2LinuxRunnerError("attempt path escaped delegated parent")
        self._binding_sha256 = runner_evidence_bindings_sha256(
            self._evidence_bindings
        )
        self._exact_caps_sha256 = exact_budget_profile_sha256(caps)
        self._state = "new"
        self._events: list[LifecycleEvent] = []
        self._parent_probe: ParentCgroupProbe | None = None
        self._attempt_created = False
        self._control_identities: tuple[
            tuple[str, CgroupNodeIdentity], ...
        ] = ()
        self._memory_events_baseline: MemoryEventsSnapshot | None = None
        self._worker_identity: PreExecWorkerIdentity | None = None
        self._last_control_snapshot: WorkerControlSnapshot | None = None
        self._bootstrap_request: PreExecBootstrapRequest | None = None
        self._method_id: str | None = None
        self._start_monotonic_ns: int | None = None
        self._end_monotonic_ns: int | None = None
        self._next_watchdog_deadline_ns: int | None = None
        self._last_wall_ns = 0
        self._last_core_ns = 0
        self._last_memory_peak_bytes = 0
        self._terminal_outcome: RunnerTerminalOutcome | None = None

    @property
    def state(self) -> str:
        return self._state

    @property
    def attempt_path(self) -> str:
        return str(self._attempt_path)

    @property
    def terminal_outcome(self) -> RunnerTerminalOutcome | None:
        return self._terminal_outcome

    @property
    def evidence_bindings(self) -> RunnerEvidenceBindings:
        return self._evidence_bindings

    def _clock_now(self) -> int:
        value = self._clock.monotonic_ns()
        _nonnegative("monotonic clock", value)
        if self._events and value < self._events[-1].monotonic_ns:
            raise A2LinuxRunnerError("monotonic clock moved backwards")
        return value

    def _append_event(
        self,
        event_kind: str,
        details: Mapping[str, str | int],
        *,
        allow_clock_fallback: bool = False,
    ) -> None:
        if event_kind not in HARDENED_EVENT_STATES:
            raise A2LinuxRunnerError("attempted to append unknown event")
        if self._events:
            prior_kind = self._events[-1].event_kind
            if event_kind not in _HARDENED_SUCCESSORS[prior_kind]:
                raise A2LinuxRunnerError("attempted invalid lifecycle event transition")
        elif event_kind != "parent-validated":
            raise A2LinuxRunnerError("first lifecycle event must validate parent")
        canonical_details = tuple(sorted(details.items()))
        _validate_event_details(event_kind, canonical_details)
        try:
            event_time = self._clock_now()
        except Exception:
            if not allow_clock_fallback:
                raise
            event_time = 0 if not self._events else self._events[-1].monotonic_ns
        prior = None if not self._events else lifecycle_event_sha256(self._events[-1])
        event = LifecycleEvent(
            attempt_id=self._attempt_id,
            runner_evidence_bindings_sha256=self._binding_sha256,
            exact_budget_profile_sha256=self._exact_caps_sha256,
            sequence=len(self._events),
            event_kind=event_kind,
            state=HARDENED_EVENT_STATES[event_kind],
            monotonic_ns=event_time,
            core_time_ns=self._last_core_ns,
            memory_peak_bytes=self._last_memory_peak_bytes,
            details=canonical_details,
            detail_sha256=_detail_sha256(dict(canonical_details)),
            prior_event_sha256=prior,
        )
        self._events.append(event)
        self._state = event.state

    def lifecycle_ledger(self) -> RunnerLifecycleLedger:
        head = None if not self._events else lifecycle_event_sha256(self._events[-1])
        outcome_digest = (
            None
            if self._terminal_outcome is None
            else runner_terminal_outcome_sha256(self._terminal_outcome)
        )
        return RunnerLifecycleLedger(
            attempt_id=self._attempt_id,
            evidence_bindings=self._evidence_bindings,
            caps=self._caps,
            final_state=self._state,
            events=tuple(self._events),
            event_chain_head_sha256=head,
            terminal_outcome_sha256=outcome_digest,
        )

    def _path_chain(self, path: PurePosixPath) -> tuple[PurePosixPath, ...]:
        current = PurePosixPath("/")
        chain = [current]
        for part in path.parts[1:]:
            current /= part
            chain.append(current)
        return tuple(chain)

    def _assert_no_symlinks(
        self, path: PurePosixPath, *, allow_missing_leaf: bool = False
    ) -> None:
        chain = self._path_chain(path)
        for index, component in enumerate(chain):
            kind = self._filesystem.lstat_kind(component)
            is_leaf = index == len(chain) - 1
            if kind == "symlink":
                raise A2LinuxRunnerError(
                    f"symlink forbidden in cgroup path {component}"
                )
            if kind == "missing" and allow_missing_leaf and is_leaf:
                return
            if kind == "missing":
                raise A2LinuxRunnerError(f"cgroup path component missing: {component}")
            if not is_leaf and kind != "directory":
                raise A2LinuxRunnerError(
                    f"cgroup path ancestor is not a directory: {component}"
                )

    def _require_directory(self, path: PurePosixPath) -> None:
        self._assert_no_symlinks(path)
        if self._filesystem.lstat_kind(path) != "directory":
            raise A2LinuxRunnerError(f"required cgroup directory missing: {path}")

    def _require_regular_file(self, path: PurePosixPath) -> None:
        self._assert_no_symlinks(path)
        if self._filesystem.lstat_kind(path) != "regular":
            raise A2LinuxRunnerError(f"required cgroup file missing: {path}")

    def _read(self, directory: PurePosixPath, name: str) -> str:
        path = directory / name
        self._require_regular_file(path)
        return self._filesystem.read_text(path)

    def _write(self, directory: PurePosixPath, name: str, value: str) -> None:
        if name in {"cgroup.procs", "cgroup.threads"}:
            raise A2LinuxRunnerError("runner may not migrate an existing task")
        path = directory / name
        self._require_regular_file(path)
        self._filesystem.write_text(path, value)

    def _capture_control_identities(
        self,
    ) -> tuple[tuple[str, CgroupNodeIdentity], ...]:
        paths = [self._root, self._parent, self._attempt_path]
        paths.extend(self._parent / name for name in _PARENT_REQUIRED_FILES)
        paths.extend(self._attempt_path / name for name in _ATTEMPT_REQUIRED_FILES)
        identities: list[tuple[str, CgroupNodeIdentity]] = []
        for path in paths:
            identity = self._filesystem.node_identity(path)
            expected_kind = "directory" if path in {
                self._root,
                self._parent,
                self._attempt_path,
            } else "regular"
            if identity.kind != expected_kind:
                raise A2LinuxRunnerError("control-node identity kind differs")
            if path == self._attempt_path or path.parent == self._attempt_path:
                if identity.owner_uid != self._manifest.controller_uid:
                    raise A2LinuxRunnerError(
                        "attempt control node is not controller-owned"
                    )
                if identity.mode & 0o022:
                    raise A2LinuxRunnerError(
                        "attempt control node is group/other writable"
                    )
            identities.append((str(path), identity))
        return tuple(sorted(identities))

    def _validate_parent(self) -> ParentCgroupProbe:
        if self._filesystem.mount_type(self._root) != "cgroup2":
            raise A2LinuxRunnerError("configured cgroup root is not cgroup2")
        self._require_directory(self._root)
        self._require_directory(self._parent)
        for name in _PARENT_REQUIRED_FILES:
            self._require_regular_file(self._parent / name)
        self._require_regular_file(self._root / "cgroup.controllers")
        self._require_regular_file(self._root / "cgroup.type")
        if _single_line("root cgroup.type", self._read(self._root, "cgroup.type")) != "domain":
            raise A2LinuxRunnerError("cgroup2 root is not a domain")
        root_controllers = _parse_space_tokens(
            "root cgroup.controllers", self._read(self._root, "cgroup.controllers")
        )
        controllers = _parse_space_tokens(
            "parent cgroup.controllers",
            self._read(self._parent, "cgroup.controllers"),
        )
        subtree_control = _parse_space_tokens(
            "parent cgroup.subtree_control",
            self._read(self._parent, "cgroup.subtree_control"),
        )
        required = set(HARDENED_REQUIRED_CONTROLLERS)
        if not required.issubset(root_controllers):
            raise A2LinuxRunnerError("cgroup2 mount lacks a required controller")
        if not required.issubset(controllers):
            raise A2LinuxRunnerError("delegated parent lacks a required controller")
        if not required.issubset(subtree_control):
            raise A2LinuxRunnerError("delegated parent has disabled controller")
        cgroup_type = _single_line(
            "parent cgroup.type", self._read(self._parent, "cgroup.type")
        )
        if cgroup_type != "domain":
            raise A2LinuxRunnerError("delegated parent is not a domain")
        if _parse_pid_membership(
            "parent cgroup.procs", self._read(self._parent, "cgroup.procs")
        ):
            raise A2LinuxRunnerError("delegated parent contains direct tasks")
        if parse_cgroup_events(
            self._read(self._parent, "cgroup.events")
        ).populated:
            raise A2LinuxRunnerError("delegated parent is already populated")
        if self._filesystem.child_directories(self._parent):
            raise A2LinuxRunnerError("delegated parent already contains cgroups")
        effective_cpus = parse_id_set(
            "parent cpuset.cpus.effective",
            self._read(self._parent, "cpuset.cpus.effective"),
        )
        effective_mems = parse_id_set(
            "parent cpuset.mems.effective",
            self._read(self._parent, "cpuset.mems.effective"),
        )
        if not set(self._manifest.cpu_ids).issubset(effective_cpus):
            raise A2LinuxRunnerError("manifest CPUs exceed delegated CPUs")
        if self._filesystem.lstat_kind(self._attempt_path) != "missing":
            raise A2LinuxRunnerError("attempt cgroup path already exists")
        self._assert_no_symlinks(self._attempt_path, allow_missing_leaf=True)
        return ParentCgroupProbe(
            controllers=controllers,
            subtree_control=subtree_control,
            effective_cpu_ids=effective_cpus,
            effective_memory_node_ids=effective_mems,
            cgroup_type=cgroup_type,
        )

    def _pids_events_max(self) -> int:
        counters = _parse_counter_map(
            "pids.events", self._read(self._attempt_path, "pids.events")
        )
        if "max" not in counters:
            raise A2LinuxRunnerError("pids.events lacks max")
        return counters["max"]

    def _fresh_accounting(self) -> None:
        if parse_cpu_stat_usage_ns(self._read(self._attempt_path, "cpu.stat")) != 0:
            raise A2LinuxRunnerError("fresh cgroup contains CPU history")
        if parse_memory_peak_bytes(self._read(self._attempt_path, "memory.peak")) != 0:
            raise A2LinuxRunnerError("fresh cgroup contains memory history")
        memory_events = parse_memory_events_local(
            self._read(self._attempt_path, "memory.events.local")
        )
        if any(memory_events_snapshot_record(memory_events).values()):
            raise A2LinuxRunnerError("fresh cgroup contains memory-event history")
        if parse_cgroup_events(
            self._read(self._attempt_path, "cgroup.events")
        ).populated:
            raise A2LinuxRunnerError("fresh cgroup is populated")
        if _canonical_decimal(
            "pids.current",
            _single_line("pids.current", self._read(self._attempt_path, "pids.current")),
        ) != 0:
            raise A2LinuxRunnerError("fresh cgroup contains a task")
        if _canonical_decimal(
            "pids.peak",
            _single_line("pids.peak", self._read(self._attempt_path, "pids.peak")),
        ) != 0 or self._pids_events_max() != 0:
            raise A2LinuxRunnerError("fresh cgroup contains pids history")
        if _parse_pid_membership(
            "cgroup.procs", self._read(self._attempt_path, "cgroup.procs")
        ) or _parse_pid_membership(
            "cgroup.threads", self._read(self._attempt_path, "cgroup.threads")
        ):
            raise A2LinuxRunnerError("fresh cgroup membership is nonempty")
        self._memory_events_baseline = memory_events

    def prepare(self) -> ParentCgroupProbe:
        if self._state != "new":
            raise A2LinuxRunnerError("prepare requires new state")
        probe = self._validate_parent()
        self._parent_probe = probe
        self._append_event(
            "parent-validated", {"probe_sha256": _record_sha256(_parent_probe_record(probe))}
        )
        try:
            self._filesystem.mkdir(self._attempt_path)
            self._attempt_created = True
            self._require_directory(self._attempt_path)
            for name in _ATTEMPT_REQUIRED_FILES:
                self._require_regular_file(self._attempt_path / name)
            self._write(
                self._attempt_path,
                "cpuset.mems",
                format_id_set(probe.effective_memory_node_ids) + "\n",
            )
            self._write(
                self._attempt_path,
                "cpuset.cpus",
                format_id_set(self._manifest.cpu_ids) + "\n",
            )
            self._write(
                self._attempt_path, "memory.max", f"{self._caps.peak_RSS_bytes}\n"
            )
            self._write(self._attempt_path, "memory.oom.group", "1\n")
            self._write(self._attempt_path, "pids.max", "1\n")
            self._assert_static_configuration()
            self._fresh_accounting()
            self._control_identities = self._capture_control_identities()
            self._assert_control_plane()
            configuration_record = {
                "attempt_path": str(self._attempt_path),
                "cpu_ids": list(self._manifest.cpu_ids),
                "memory_node_ids": list(probe.effective_memory_node_ids),
                "memory_max_bytes": self._caps.peak_RSS_bytes,
                "pids_max": 1,
                "node_identities": _configuration_identity_record(
                    self._control_identities
                ),
            }
            self._append_event(
                "cgroup-prepared",
                {"configuration_sha256": _record_sha256(configuration_record)},
            )
            return probe
        except Exception as error:
            self._best_effort_prepare_cleanup()
            self._mark_broken("prepare-failure")
            if isinstance(error, A2LinuxRunnerError):
                raise
            raise A2LinuxRunnerError("cgroup preparation failed") from error

    def _best_effort_prepare_cleanup(self) -> None:
        if not self._attempt_created:
            return
        try:
            self._write(self._attempt_path, "cgroup.kill", "1\n")
        except Exception:
            pass
        try:
            if not parse_cgroup_events(
                self._read(self._attempt_path, "cgroup.events")
            ).populated:
                self._filesystem.rmdir(self._attempt_path)
                self._attempt_created = False
        except Exception:
            pass

    def _mark_broken(self, failure_code: str) -> None:
        if self._state in {"broken", "cleaned"}:
            return
        try:
            self._append_event(
                "runner-broken",
                {"failure_code": failure_code},
                allow_clock_fallback=True,
            )
        except Exception:
            self._state = "broken"

    def _assert_static_configuration(self) -> None:
        if _single_line(
            "attempt cgroup.type", self._read(self._attempt_path, "cgroup.type")
        ) != "domain":
            raise A2LinuxRunnerError("attempt leaf is not a domain")
        if parse_id_set(
            "attempt cpuset.cpus.effective",
            self._read(self._attempt_path, "cpuset.cpus.effective"),
        ) != self._manifest.cpu_ids:
            raise A2LinuxRunnerError("attempt effective CPU set differs")
        assert self._parent_probe is not None
        if parse_id_set(
            "attempt cpuset.mems.effective",
            self._read(self._attempt_path, "cpuset.mems.effective"),
        ) != self._parent_probe.effective_memory_node_ids:
            raise A2LinuxRunnerError("attempt effective memory-node set differs")
        if _canonical_decimal(
            "attempt memory.max",
            _single_line(
                "attempt memory.max", self._read(self._attempt_path, "memory.max")
            ),
        ) != self._caps.peak_RSS_bytes:
            raise A2LinuxRunnerError("attempt memory.max readback differs")
        if _canonical_decimal(
            "attempt memory.oom.group",
            _single_line(
                "attempt memory.oom.group",
                self._read(self._attempt_path, "memory.oom.group"),
            ),
        ) != 1:
            raise A2LinuxRunnerError("memory.oom.group is not enabled")
        if _canonical_decimal(
            "attempt pids.max",
            _single_line("attempt pids.max", self._read(self._attempt_path, "pids.max")),
        ) != 1:
            raise A2LinuxRunnerError("pids.max is not exactly one")
        if self._pids_events_max() != 0:
            raise A2LinuxRunnerError("worker attempted to create a thread or child")
        pids_peak = _canonical_decimal(
            "attempt pids.peak",
            _single_line(
                "attempt pids.peak", self._read(self._attempt_path, "pids.peak")
            ),
        )
        if pids_peak > 1:
            raise A2LinuxRunnerError("attempt contained multiple tasks")

    def _assert_control_plane(self) -> None:
        if self._filesystem.mount_type(self._root) != "cgroup2":
            raise A2LinuxRunnerError("cgroup mount identity changed")
        self._require_directory(self._root)
        self._require_directory(self._parent)
        self._require_directory(self._attempt_path)
        if self._filesystem.child_directories(self._parent) != (
            self._attempt_path.name,
        ):
            raise A2LinuxRunnerError("delegated parent child set changed")
        if self._filesystem.child_directories(self._attempt_path):
            raise A2LinuxRunnerError("worker created a child cgroup")
        if _parse_pid_membership(
            "parent cgroup.procs", self._read(self._parent, "cgroup.procs")
        ):
            raise A2LinuxRunnerError("task migrated into delegated parent")
        self._assert_static_configuration()
        if self._control_identities:
            observed = self._capture_control_identities()
            if observed != self._control_identities:
                raise A2LinuxRunnerError("cgroup control-node identity changed")

    def _validate_worker_identity(
        self,
        identity: PreExecWorkerIdentity,
        request: PreExecBootstrapRequest,
    ) -> None:
        if not isinstance(identity, PreExecWorkerIdentity):
            raise TypeError("bootstrap must return PreExecWorkerIdentity")
        if identity.bootstrap_request_sha256 != pre_exec_bootstrap_request_sha256(
            request
        ):
            raise A2LinuxRunnerError("worker identity names another request")
        if identity.cgroup_path != str(self._attempt_path):
            raise A2LinuxRunnerError("worker was created outside the attempt leaf")

    def _validate_control_snapshot(
        self,
        snapshot: WorkerControlSnapshot,
        *,
        phase: str,
    ) -> None:
        identity = self._worker_identity
        if identity is None:
            raise A2LinuxRunnerError("worker identity is absent")
        if not isinstance(snapshot, WorkerControlSnapshot):
            raise TypeError("bootstrap must return WorkerControlSnapshot")
        expected_identity_digest = pre_exec_worker_identity_sha256(identity)
        exact_fields = {
            "worker_identity_sha256": expected_identity_digest,
            "pid": identity.pid,
            "pidfd_identity_sha256": identity.pidfd_identity_sha256,
            "process_identity_sha256": identity.process_identity_sha256,
            "process_starttime_ticks": identity.process_starttime_ticks,
            "thread_group_id": identity.thread_group_id,
            "thread_ids": identity.thread_ids,
            "cgroup_path": str(self._attempt_path),
            "descendant_process_ids": (),
            "cpu_affinity": self._manifest.cpu_ids,
            "thread_environment": self._manifest.thread_environment,
            "network_policy_manifest_sha256": (
                self._manifest.network_policy_manifest_sha256
            ),
            "controller_uid": self._manifest.controller_uid,
            "worker_uid": self._manifest.worker_uid,
            "worker_gid": self._manifest.worker_gid,
            "effective_capabilities": (),
            "has_cgroupfs_mount": False,
            "open_cgroup_control_fds": 0,
            "may_write_cgroupfs": False,
            "pidfd_alive": True,
            "phase": phase,
        }
        for name, expected in exact_fields.items():
            if getattr(snapshot, name) != expected:
                raise A2LinuxRunnerError(
                    f"worker control invariant differs: {name}"
                )
        self._assert_control_plane()
        if parse_cgroup_events(
            self._read(self._attempt_path, "cgroup.events")
        ) != CgroupEventsSnapshot(populated=True, frozen=False):
            raise A2LinuxRunnerError("worker leaf is not exclusively active")
        expected_membership = (identity.pid,)
        if _parse_pid_membership(
            "attempt cgroup.procs", self._read(self._attempt_path, "cgroup.procs")
        ) != expected_membership:
            raise A2LinuxRunnerError("attempt process membership differs")
        if _parse_pid_membership(
            "attempt cgroup.threads",
            self._read(self._attempt_path, "cgroup.threads"),
        ) != expected_membership:
            raise A2LinuxRunnerError("attempt thread membership differs")
        if _canonical_decimal(
            "attempt pids.current",
            _single_line(
                "attempt pids.current",
                self._read(self._attempt_path, "pids.current"),
            ),
        ) != 1:
            raise A2LinuxRunnerError("attempt task count differs")
        if _canonical_decimal(
            "attempt pids.peak",
            _single_line(
                "attempt pids.peak", self._read(self._attempt_path, "pids.peak")
            ),
        ) != 1:
            raise A2LinuxRunnerError("attempt peak task count differs")
        self._last_control_snapshot = snapshot

    def _observation(
        self, *, end_monotonic_ns: int | None = None
    ) -> RunnerObservation:
        if self._start_monotonic_ns is None:
            raise A2LinuxRunnerError("runner start time is absent")
        now = self._clock_now() if end_monotonic_ns is None else end_monotonic_ns
        _nonnegative("observation end time", now)
        if now < self._start_monotonic_ns:
            raise A2LinuxRunnerError("observation precedes worker bootstrap")
        core_time = parse_cpu_stat_usage_ns(
            self._read(self._attempt_path, "cpu.stat")
        )
        memory_peak = parse_memory_peak_bytes(
            self._read(self._attempt_path, "memory.peak")
        )
        wall_time = now - self._start_monotonic_ns
        if (
            wall_time < self._last_wall_ns
            or core_time < self._last_core_ns
            or memory_peak < self._last_memory_peak_bytes
        ):
            raise A2LinuxRunnerError("resource counters moved backwards")
        decision = arbitrate_continuous_caps(
            core_time_ns=core_time,
            wall_time_ns=wall_time,
            peak_RSS_bytes=memory_peak,
            caps=self._caps,
        )
        self._last_wall_ns = wall_time
        self._last_core_ns = core_time
        self._last_memory_peak_bytes = memory_peak
        return RunnerObservation(
            wall_time_ns=wall_time,
            core_time_ns=core_time,
            peak_RSS_bytes=memory_peak,
            cap_decision=decision,
        )

    def start_worker(
        self,
        *,
        method_id: str,
        worker_spec_sha256: str,
        input_artifact_sha256: str,
    ) -> PreExecWorkerIdentity:
        if self._state != "prepared":
            raise A2LinuxRunnerError("worker start requires prepared state")
        _identifier("method_id", method_id)
        _sha256("worker_spec_sha256", worker_spec_sha256)
        _sha256("input_artifact_sha256", input_artifact_sha256)
        self._assert_control_plane()
        self._fresh_accounting()
        self._start_monotonic_ns = self._clock_now()
        self._method_id = method_id
        request = PreExecBootstrapRequest(
            attempt_id=self._attempt_id,
            attempt_cgroup_path=str(self._attempt_path),
            attempt_cgroup_identity_sha256=cgroup_node_identity_sha256(
                dict(self._control_identities)[str(self._attempt_path)]
            ),
            runner_evidence_bindings_sha256=self._binding_sha256,
            exact_budget_profile_sha256=self._exact_caps_sha256,
            protocol_run_spec_sha256=(
                self._evidence_bindings.protocol_run_spec_sha256
            ),
            method_id=method_id,
            worker_spec_sha256=worker_spec_sha256,
            input_artifact_sha256=input_artifact_sha256,
            cpu_affinity=self._manifest.cpu_ids,
            thread_environment=self._manifest.thread_environment,
            network_policy_manifest_sha256=(
                self._manifest.network_policy_manifest_sha256
            ),
            controller_uid=self._manifest.controller_uid,
            worker_uid=self._manifest.worker_uid,
            worker_gid=self._manifest.worker_gid,
        )
        self._bootstrap_request = request
        try:
            identity = self._bootstrap.create_pre_exec_worker(request)
            self._worker_identity = identity
            self._validate_worker_identity(identity, request)
            snapshot = self._bootstrap.inspect_worker(identity)
            if not isinstance(snapshot, WorkerControlSnapshot):
                raise TypeError("bootstrap must return WorkerControlSnapshot")
            initial_observation = self._observation()
            self._append_event(
                "bootstrap-created",
                {
                    "bootstrap_request_sha256": pre_exec_bootstrap_request_sha256(
                        request
                    ),
                    "control_snapshot_sha256": worker_control_snapshot_sha256(
                        snapshot
                    ),
                    "initial_observation_sha256": runner_observation_sha256(
                        initial_observation
                    ),
                    "worker_identity_sha256": pre_exec_worker_identity_sha256(
                        identity
                    ),
                },
            )
            try:
                self._validate_control_snapshot(snapshot, phase="pre-exec")
            except Exception:
                self._append_event(
                    "control-invariant-violation",
                    {
                        "control_snapshot_sha256": worker_control_snapshot_sha256(
                            snapshot
                        ),
                        "violation_code": "pre-exec-control-invariant",
                    },
                )
                self._kill_and_finalize(
                    reason_code="pre-exec-control-invariant",
                    classification_override="control-invariant-failure",
                    outcome_override="control-invariant-failure",
                )
                raise A2LinuxRunnerError("pre-exec worker invariant failed")
            if initial_observation.cap_decision is not None:
                self._append_event(
                    "cap-observed",
                    {
                        "cap_decision_sha256": continuous_cap_decision_sha256(
                            initial_observation.cap_decision
                        ),
                        "phase": "initial",
                    },
                )
                self._kill_and_finalize(
                    reason_code=initial_observation.cap_decision.stop_code
                )
                return identity
            self._bootstrap.release_pre_exec_worker(identity)
            running_snapshot = self._bootstrap.inspect_worker(identity)
            if not isinstance(running_snapshot, WorkerControlSnapshot):
                raise TypeError("bootstrap must return WorkerControlSnapshot")
            try:
                self._validate_control_snapshot(running_snapshot, phase="running")
            except Exception:
                self._append_event(
                    "control-invariant-violation",
                    {
                        "control_snapshot_sha256": worker_control_snapshot_sha256(
                            running_snapshot
                        ),
                        "violation_code": "release-control-invariant",
                    },
                )
                self._kill_and_finalize(
                    reason_code="release-control-invariant",
                    classification_override="control-invariant-failure",
                    outcome_override="control-invariant-failure",
                )
                raise A2LinuxRunnerError("released worker invariant failed")
            self._append_event(
                "worker-released",
                {
                    "control_snapshot_sha256": worker_control_snapshot_sha256(
                        running_snapshot
                    ),
                    "worker_identity_sha256": pre_exec_worker_identity_sha256(
                        identity
                    ),
                },
            )
            self._next_watchdog_deadline_ns = (
                self._start_monotonic_ns + self._manifest.monitor_interval_ns
            )
            self._append_event(
                "watchdog-started",
                {
                    "maximum_lateness_ns": (
                        self._manifest.maximum_monitor_lateness_ns
                    ),
                    "monitor_interval_ns": self._manifest.monitor_interval_ns,
                },
            )
            return identity
        except Exception as error:
            if self._worker_identity is None:
                try:
                    self._write(self._attempt_path, "cgroup.kill", "1\n")
                except Exception:
                    pass
                self._mark_broken("bootstrap-atomicity-failure")
            elif self._state not in {"terminated", "broken"}:
                try:
                    if self._events[-1].event_kind == "bootstrap-created":
                        snapshot = self._last_control_snapshot
                        if snapshot is not None:
                            self._append_event(
                                "control-invariant-violation",
                                {
                                    "control_snapshot_sha256": (
                                        worker_control_snapshot_sha256(snapshot)
                                    ),
                                    "violation_code": "bootstrap-release-failure",
                                },
                            )
                            self._kill_and_finalize(
                                reason_code="bootstrap-release-failure",
                                classification_override="control-invariant-failure",
                                outcome_override="infrastructure-failure",
                            )
                        else:
                            self._mark_broken("bootstrap-release-failure")
                    else:
                        self._mark_broken("bootstrap-failure")
                except Exception:
                    self._mark_broken("bootstrap-failure")
            if isinstance(error, A2LinuxRunnerError):
                raise
            raise A2LinuxRunnerError("trusted worker bootstrap failed") from error

    def _validate_termination_report(
        self, report: WorkerTerminationReport
    ) -> None:
        identity = self._worker_identity
        if identity is None:
            raise A2LinuxRunnerError("worker identity is absent")
        if not isinstance(report, WorkerTerminationReport):
            raise TypeError("bootstrap must return WorkerTerminationReport")
        expected = {
            "worker_identity_sha256": pre_exec_worker_identity_sha256(identity),
            "pid": identity.pid,
            "pidfd_identity_sha256": identity.pidfd_identity_sha256,
            "process_starttime_ticks": identity.process_starttime_ticks,
        }
        for name, value in expected.items():
            if getattr(report, name) != value:
                raise A2LinuxRunnerError(
                    f"termination report identity differs: {name}"
                )

    def _termination_and_population(
        self,
    ) -> tuple[WorkerTerminationReport | None, CgroupEventsSnapshot]:
        identity = self._worker_identity
        if identity is None:
            raise A2LinuxRunnerError("worker identity is absent")
        report = self._bootstrap.poll_termination(identity)
        if report is not None:
            self._validate_termination_report(report)
        events = parse_cgroup_events(
            self._read(self._attempt_path, "cgroup.events")
        )
        if report is None and not events.populated:
            repeated = self._bootstrap.poll_termination(identity)
            if repeated is not None:
                self._validate_termination_report(repeated)
                report = repeated
        return report, events

    def _watchdog_control_failure(
        self,
        *,
        violation_code: str,
        classification: str = "control-invariant-failure",
        outcome_code: str = "control-invariant-failure",
    ) -> RunnerTerminalOutcome:
        snapshot = self._last_control_snapshot
        if snapshot is None:
            self._mark_broken("control-evidence-unavailable")
            raise A2LinuxRunnerError("control snapshot evidence is unavailable")
        self._end_monotonic_ns = self._clock_now()
        self._append_event(
            "control-invariant-violation",
            {
                "control_snapshot_sha256": worker_control_snapshot_sha256(snapshot),
                "violation_code": violation_code,
            },
        )
        return self._kill_and_finalize(
            reason_code=violation_code,
            classification_override=classification,
            outcome_override=outcome_code,
        )

    def _watchdog_tick(self) -> RunnerTerminalOutcome | None:
        if self._state != "running":
            raise A2LinuxRunnerError("watchdog tick requires running state")
        identity = self._worker_identity
        if identity is None:
            raise A2LinuxRunnerError("worker identity is absent")
        try:
            self._assert_control_plane()
            report, cgroup_events = self._termination_and_population()
            if report is not None:
                self._end_monotonic_ns = self._clock_now()
                if cgroup_events.populated:
                    return self._watchdog_control_failure(
                        violation_code="untracked-descendant-after-worker-exit"
                    )
                return self._finalize_natural_exit(report)
            if not cgroup_events.populated:
                snapshot = self._bootstrap.inspect_worker(identity)
                if not isinstance(snapshot, WorkerControlSnapshot):
                    raise TypeError("bootstrap must return WorkerControlSnapshot")
                if snapshot.pidfd_alive:
                    return self._watchdog_control_failure(
                        violation_code="worker-cgroup-escape",
                        classification="escape",
                        outcome_code="escape",
                    )
                self._mark_broken("pidfd-status-without-wait-report")
                raise A2LinuxRunnerError("dead pidfd lacks a reaped wait report")
            snapshot = self._bootstrap.inspect_worker(identity)
            if not isinstance(snapshot, WorkerControlSnapshot):
                raise TypeError("bootstrap must return WorkerControlSnapshot")
            try:
                self._validate_control_snapshot(snapshot, phase="running")
            except Exception:
                repeated_report, repeated_events = self._termination_and_population()
                if repeated_report is not None and not repeated_events.populated:
                    self._end_monotonic_ns = self._clock_now()
                    return self._finalize_natural_exit(repeated_report)
                return self._watchdog_control_failure(
                    violation_code="recurring-worker-control-invariant"
                )
            observation = self._observation()
            self._append_event(
                "sample",
                {
                    "control_snapshot_sha256": worker_control_snapshot_sha256(
                        snapshot
                    ),
                    "observation_sha256": runner_observation_sha256(observation),
                },
            )
            if observation.cap_decision is not None:
                self._end_monotonic_ns = self._clock_now()
                self._append_event(
                    "cap-observed",
                    {
                        "cap_decision_sha256": continuous_cap_decision_sha256(
                            observation.cap_decision
                        ),
                        "phase": "watchdog",
                    },
                )
                return self._kill_and_finalize(
                    reason_code=observation.cap_decision.stop_code
                )
            return None
        except A2LinuxRunnerError:
            if self._state == "running":
                try:
                    return self._watchdog_control_failure(
                        violation_code="watchdog-accounting-or-control-failure",
                        outcome_code="infrastructure-failure",
                    )
                except Exception:
                    self._mark_broken("watchdog-failure")
            elif self._state in {"prepared", "stopping"}:
                self._mark_broken("terminal-evidence-failure")
            raise
        except Exception as error:
            if self._state == "running":
                try:
                    self._watchdog_control_failure(
                        violation_code="watchdog-adapter-failure",
                        outcome_code="infrastructure-failure",
                    )
                except Exception:
                    self._mark_broken("watchdog-adapter-failure")
            raise A2LinuxRunnerError("watchdog adapter failed") from error

    def run_watchdog(self) -> RunnerTerminalOutcome:
        """Own monitoring cadence until the attempt has terminal evidence."""

        if self._state == "terminated" and self._terminal_outcome is not None:
            return self._terminal_outcome
        if self._state != "running" or self._next_watchdog_deadline_ns is None:
            raise A2LinuxRunnerError("watchdog requires a released worker")
        while self._state == "running":
            deadline = self._next_watchdog_deadline_ns
            now = self._clock_now()
            if now < deadline:
                self._clock.sleep_ns(deadline - now)
                now = self._clock_now()
            if now > deadline + self._manifest.maximum_monitor_lateness_ns:
                return self._watchdog_control_failure(
                    violation_code="watchdog-deadline-missed",
                    outcome_code="infrastructure-failure",
                )
            outcome = self._watchdog_tick()
            if outcome is not None:
                return outcome
            self._next_watchdog_deadline_ns = (
                deadline + self._manifest.monitor_interval_ns
            )
        if self._terminal_outcome is None:
            raise A2LinuxRunnerError("watchdog stopped without terminal evidence")
        return self._terminal_outcome

    def _removed_raw_discrete_cap_termination(self) -> RunnerTerminalOutcome:
        raise A2LinuxRunnerError(
            "raw discrete-cap assertions are forbidden; an opaque cap-bound "
            "accountant terminal receipt does not yet exist"
        )

    def _kill_and_finalize(
        self,
        *,
        reason_code: str,
        classification_override: str | None = None,
        outcome_override: str | None = None,
    ) -> RunnerTerminalOutcome:
        _identifier("kill reason", reason_code)
        identity = self._worker_identity
        if identity is None:
            raise A2LinuxRunnerError("cannot kill without worker identity")
        if self._state not in {"prepared", "running", "stopping"}:
            raise A2LinuxRunnerError("runner is not killable from its current state")
        if self._end_monotonic_ns is None:
            self._end_monotonic_ns = self._clock_now()
        if not self._events or self._events[-1].event_kind != "kill-requested":
            self._append_event("kill-requested", {"reason_code": reason_code})
        try:
            self._bootstrap.kill_via_pidfd(identity)
            self._write(self._attempt_path, "cgroup.kill", "1\n")
            report: WorkerTerminationReport | None = None
            drain_poll = 0
            for drain_poll in range(self._max_drain_polls):
                candidate = self._bootstrap.poll_termination(identity)
                if candidate is not None:
                    self._validate_termination_report(candidate)
                    report = candidate
                events = parse_cgroup_events(
                    self._read(self._attempt_path, "cgroup.events")
                )
                if report is not None and not events.populated:
                    break
                if drain_poll + 1 < self._max_drain_polls:
                    self._clock.sleep_ns(self._drain_poll_interval_ns)
            else:
                raise A2LinuxRunnerError(
                    "whole-group kill did not drain and yield pidfd wait evidence"
                )
            assert report is not None
            self._append_event(
                "cgroup-drained", {"drain_poll_count": drain_poll}
            )
            return self._finish_terminal(
                report=report,
                kill_reason_code=reason_code,
                classification_override=classification_override,
                outcome_override=outcome_override,
            )
        except Exception as error:
            self._mark_broken("kill-drain-or-wait-failure")
            if isinstance(error, A2LinuxRunnerError):
                raise
            raise A2LinuxRunnerError("whole-group kill failed") from error

    def _finalize_natural_exit(
        self, report: WorkerTerminationReport
    ) -> RunnerTerminalOutcome:
        self._validate_termination_report(report)
        if self._end_monotonic_ns is None:
            self._end_monotonic_ns = self._clock_now()
        self._append_event(
            "exit-observed",
            {
                "exit_source": "pidfd-waitid",
                "termination_report_sha256": worker_termination_report_sha256(
                    report
                ),
            },
        )
        if parse_cgroup_events(
            self._read(self._attempt_path, "cgroup.events")
        ).populated:
            raise A2LinuxRunnerError("worker exit left an untracked descendant")
        self._append_event("cgroup-drained", {"drain_poll_count": 0})
        return self._finish_terminal(report=report, kill_reason_code=None)

    def _read_final_accounting_sample(
        self,
    ) -> tuple[
        int,
        int,
        MemoryEventsSnapshot,
        CgroupEventsSnapshot,
    ]:
        before = parse_cgroup_events(
            self._read(self._attempt_path, "cgroup.events")
        )
        if before.populated:
            raise A2LinuxRunnerError("final accounting began before cgroup drain")
        core_time = parse_cpu_stat_usage_ns(
            self._read(self._attempt_path, "cpu.stat")
        )
        memory_peak = parse_memory_peak_bytes(
            self._read(self._attempt_path, "memory.peak")
        )
        memory_events = parse_memory_events_local(
            self._read(self._attempt_path, "memory.events.local")
        )
        after = parse_cgroup_events(
            self._read(self._attempt_path, "cgroup.events")
        )
        if after.populated:
            raise A2LinuxRunnerError("cgroup repopulated during final accounting")
        if _canonical_decimal(
            "final pids.current",
            _single_line(
                "final pids.current", self._read(self._attempt_path, "pids.current")
            ),
        ) != 0:
            raise A2LinuxRunnerError("final task count is nonzero")
        if _parse_pid_membership(
            "final cgroup.procs", self._read(self._attempt_path, "cgroup.procs")
        ) or _parse_pid_membership(
            "final cgroup.threads",
            self._read(self._attempt_path, "cgroup.threads"),
        ):
            raise A2LinuxRunnerError("final cgroup membership is nonempty")
        self._assert_control_plane()
        return core_time, memory_peak, memory_events, after

    def _stable_final_accounting(
        self,
    ) -> tuple[RunnerObservation, MemoryEventsSnapshot, CgroupEventsSnapshot]:
        if self._end_monotonic_ns is None or self._start_monotonic_ns is None:
            raise A2LinuxRunnerError("terminal wall-time boundary is absent")
        previous: tuple[
            int,
            int,
            MemoryEventsSnapshot,
            CgroupEventsSnapshot,
        ] | None = None
        for poll in range(self._max_drain_polls):
            current = self._read_final_accounting_sample()
            if previous == current:
                core_time, memory_peak, memory_events, cgroup_events = current
                if (
                    core_time < self._last_core_ns
                    or memory_peak < self._last_memory_peak_bytes
                ):
                    raise A2LinuxRunnerError("final resource counters moved backwards")
                wall_time = self._end_monotonic_ns - self._start_monotonic_ns
                if wall_time < self._last_wall_ns:
                    raise A2LinuxRunnerError("final wall time moved backwards")
                decision = arbitrate_continuous_caps(
                    core_time_ns=core_time,
                    wall_time_ns=wall_time,
                    peak_RSS_bytes=memory_peak,
                    caps=self._caps,
                )
                self._last_core_ns = core_time
                self._last_memory_peak_bytes = memory_peak
                self._last_wall_ns = wall_time
                return (
                    RunnerObservation(
                        wall_time_ns=wall_time,
                        core_time_ns=core_time,
                        peak_RSS_bytes=memory_peak,
                        cap_decision=decision,
                    ),
                    memory_events,
                    cgroup_events,
                )
            previous = current
            if poll + 1 < self._max_drain_polls:
                self._clock.sleep_ns(self._drain_poll_interval_ns)
        raise A2LinuxRunnerError("final cgroup accounting did not stabilize")

    def _finish_terminal(
        self,
        *,
        report: WorkerTerminationReport,
        kill_reason_code: str | None,
        classification_override: str | None = None,
        outcome_override: str | None = None,
    ) -> RunnerTerminalOutcome:
        observation, memory_events, cgroup_events = self._stable_final_accounting()
        baseline = self._memory_events_baseline
        if baseline is None:
            raise A2LinuxRunnerError("memory-event baseline is absent")
        if (
            memory_events.max < baseline.max
            or memory_events.oom < baseline.oom
            or memory_events.oom_kill < baseline.oom_kill
        ):
            raise A2LinuxRunnerError("memory event counters moved backwards")
        self._append_event(
            "final-accounting",
            {
                "cap_decision_sha256": continuous_cap_decision_sha256(
                    observation.cap_decision
                ),
                "cgroup_events_sha256": cgroup_events_snapshot_sha256(
                    cgroup_events
                ),
                "memory_events_sha256": memory_events_snapshot_sha256(
                    memory_events
                ),
                "observation_sha256": runner_observation_sha256(observation),
            },
        )
        if observation.cap_decision is not None:
            self._append_event(
                "final-cap-observed",
                {
                    "cap_decision_sha256": continuous_cap_decision_sha256(
                        observation.cap_decision
                    )
                },
            )
        max_delta = memory_events.max - baseline.max
        oom_delta = memory_events.oom - baseline.oom
        oom_kill_delta = memory_events.oom_kill - baseline.oom_kill
        if oom_kill_delta:
            if report.term_signal != 9:
                raise A2LinuxRunnerError("OOM counter lacks matching SIGKILL evidence")
            classification = "oom-kill"
            outcome_code = "oom-kill"
        elif max_delta or oom_delta:
            classification = "memory-cap-event"
            outcome_code = "memory-cap"
        elif classification_override is not None:
            classification = classification_override
            assert outcome_override is not None
            outcome_code = outcome_override
        elif kill_reason_code is not None:
            classification = "runner-kill"
            if kill_reason_code in {"memory-cap", "wall-cap", "work-cap"}:
                outcome_code = kill_reason_code
            elif observation.cap_decision is not None:
                outcome_code = observation.cap_decision.stop_code
            else:
                outcome_code = "infrastructure-failure"
        elif report.exit_code == 0:
            classification = "clean-exit"
            outcome_code = (
                "clean-exit"
                if observation.cap_decision is None
                else observation.cap_decision.stop_code
            )
        elif report.exit_code is not None:
            classification = "nonzero-exit"
            outcome_code = (
                "nonzero-exit"
                if observation.cap_decision is None
                else observation.cap_decision.stop_code
            )
        else:
            classification = "signal"
            outcome_code = (
                "signal"
                if observation.cap_decision is None
                else observation.cap_decision.stop_code
            )
        outcome = RunnerTerminalOutcome(
            attempt_id=self._attempt_id,
            classification=classification,
            outcome_code=outcome_code,
            final_observation=observation,
            final_memory_events=memory_events,
            final_cgroup_events=cgroup_events,
            termination_report=report,
            cap_decision=observation.cap_decision,
            kill_reason_code=kill_reason_code,
        )
        outcome_digest = runner_terminal_outcome_sha256(outcome)
        self._terminal_outcome = outcome
        self._append_event(
            "termination-classified",
            {
                "classification": classification,
                "outcome_code": outcome_code,
                "terminal_outcome_sha256": outcome_digest,
                "termination_report_sha256": worker_termination_report_sha256(
                    report
                ),
            },
        )
        return outcome

    def cleanup(self) -> None:
        if self._state != "terminated":
            raise A2LinuxRunnerError("cleanup requires terminated state")
        self._assert_control_plane()
        if parse_cgroup_events(
            self._read(self._attempt_path, "cgroup.events")
        ).populated:
            raise A2LinuxRunnerError("cannot remove a populated cgroup")
        if self._filesystem.child_directories(self._attempt_path):
            raise A2LinuxRunnerError("cannot remove a cgroup with children")
        self._filesystem.rmdir(self._attempt_path)
        self._attempt_created = False
        self._append_event(
            "cgroup-cleaned",
            {"attempt_path_sha256": _record_sha256(str(self._attempt_path))},
            allow_clock_fallback=True,
        )

    def build_attempt_receipt(
        self,
        budget_ledger: BudgetLedger,
        *,
        budget_caps: BudgetCaps,
    ) -> A2AttemptReceipt:
        if self._state not in {"terminated", "cleaned"}:
            raise A2LinuxRunnerError("attempt receipt requires terminal lifecycle")
        if self._terminal_outcome is None or self._method_id is None:
            raise A2LinuxRunnerError("attempt receipt lacks terminal evidence")
        if not isinstance(budget_ledger, BudgetLedger):
            raise TypeError("budget_ledger must be BudgetLedger")
        if not isinstance(budget_caps, BudgetCaps):
            raise TypeError("budget_caps must be BudgetCaps")
        if budget_caps != self._caps:
            raise A2LinuxRunnerError(
                "discrete accountant cap vector differs from runner caps"
            )
        validate_budget_ledger_for_runner_receipt(
            ledger=budget_ledger,
            caps=self._caps,
            attempt_id=self._attempt_id,
            method_id=self._method_id,
        )
        final = self._terminal_outcome.final_observation
        snapshot = budget_ledger.final_snapshot
        if (
            snapshot.core_time_ns != final.core_time_ns
            or snapshot.wall_time_ns != final.wall_time_ns
            or snapshot.peak_RSS_bytes != final.peak_RSS_bytes
        ):
            raise A2LinuxRunnerError(
                "budget ledger continuous totals differ from cgroup evidence"
            )
        reasons = {
            "opaque-external-authorization-unavailable",
            "synthetic-structure-only-authorization",
        }
        expected_budget_stop = (
            "completed"
            if self._terminal_outcome.outcome_code == "clean-exit"
            else self._terminal_outcome.outcome_code
            if self._terminal_outcome.outcome_code
            in {"memory-cap", "wall-cap", "work-cap"}
            else None
        )
        if expected_budget_stop is None:
            reasons.add("process-did-not-complete-or-hit-a-frozen-cap")
        elif budget_ledger.stop_code != expected_budget_stop:
            reasons.add("budget-and-runner-stop-codes-differ")
        lifecycle = self.lifecycle_ledger()
        return A2AttemptReceipt(
            attempt_id=self._attempt_id,
            method_id=self._method_id,
            protocol_run_spec_sha256=(
                self._evidence_bindings.protocol_run_spec_sha256
            ),
            runner_evidence_bindings_sha256=self._binding_sha256,
            exact_budget_profile_sha256=self._exact_caps_sha256,
            lifecycle_ledger_sha256=lifecycle_ledger_sha256(lifecycle),
            terminal_outcome_sha256=runner_terminal_outcome_sha256(
                self._terminal_outcome
            ),
            budget_ledger_sha256=budget_ledger_sha256(budget_ledger),
            budget_final_snapshot_sha256=_record_sha256(
                budget_snapshot_record(snapshot)
            ),
            outcome_code=self._terminal_outcome.outcome_code,
            budget_stop_code=budget_ledger.stop_code,
            confirmatory_eligible=False,
            ineligibility_reasons=tuple(sorted(reasons)),
        )
