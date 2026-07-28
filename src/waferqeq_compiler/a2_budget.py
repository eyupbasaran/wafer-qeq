"""Pure equal-budget accounting core for prospective A2 methods.

The accounting core uses injectable clocks and a memory probe.  A future
Linux runner must supply whole-cgroup measurements; this module alone does
not establish host isolation or process-tree accounting and does not
authorize validation or held-out execution.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import hashlib
import json
from typing import TypeVar


BUDGET_SCHEMA = "waferqeq.a2-budget-ledger"
BUDGET_VERSION = 1
BUDGET_DIMENSIONS = (
    "core_time_ns",
    "wall_time_ns",
    "peak_RSS_bytes",
    "verifier_calls",
    "tree_candidates",
    "complete_schedule_candidates",
    "solver_queries",
    "persistent_state_bytes",
)
CONTINUOUS_CAP_PRIORITY = (
    "peak_RSS_bytes",
    "wall_time_ns",
    "core_time_ns",
)
WORK_DIMENSIONS = (
    "verifier_calls",
    "tree_candidates",
    "complete_schedule_candidates",
    "solver_queries",
    "persistent_state_bytes",
)
T = TypeVar("T")


class A2BudgetError(ValueError):
    """Raised when a budget record or accounting operation is invalid."""


class BudgetExceeded(A2BudgetError):
    """Raised before work that would exceed a frozen cap."""

    def __init__(
        self,
        *,
        stop_code: str,
        primary_dimension: str,
        exceeded_dimensions: tuple[str, ...],
    ) -> None:
        self.stop_code = stop_code
        self.primary_dimension = primary_dimension
        self.exceeded_dimensions = exceeded_dimensions
        super().__init__(
            f"{stop_code}: {primary_dimension}; "
            f"exceeded={','.join(exceeded_dimensions)}"
        )


def _ascii(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise A2BudgetError(f"{name} must be a nonempty string")
    try:
        value.encode("ascii")
    except UnicodeEncodeError as error:
        raise A2BudgetError(f"{name} must be ASCII") from error


def _nonnegative(name: str, value: object) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise A2BudgetError(f"{name} must be a nonnegative integer")


def _positive(name: str, value: object) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise A2BudgetError(f"{name} must be a positive integer")


def _sha256(name: str, value: object, *, optional: bool = False) -> None:
    if optional and value is None:
        return
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise A2BudgetError(f"{name} must be a lowercase SHA-256 digest")


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


@dataclass(frozen=True, slots=True)
class BudgetCaps:
    profile_id: str
    core_time_ns: int
    wall_time_ns: int
    peak_RSS_bytes: int
    verifier_calls: int
    tree_candidates: int
    complete_schedule_candidates: int
    solver_queries: int
    persistent_state_bytes: int

    def __post_init__(self) -> None:
        _ascii("profile_id", self.profile_id)
        for name in BUDGET_DIMENSIONS:
            _positive(name, getattr(self, name))


@dataclass(frozen=True, slots=True)
class BudgetSnapshot:
    core_time_ns: int
    wall_time_ns: int
    peak_RSS_bytes: int
    verifier_calls: int
    tree_candidates: int
    complete_schedule_candidates: int
    solver_queries: int
    persistent_state_bytes: int

    def __post_init__(self) -> None:
        for name in BUDGET_DIMENSIONS:
            _nonnegative(name, getattr(self, name))


@dataclass(frozen=True, slots=True)
class BudgetEvent:
    sequence: int
    event_kind: str
    amount: int
    identity_sha256: str | None
    snapshot: BudgetSnapshot
    prior_event_sha256: str | None

    def __post_init__(self) -> None:
        _nonnegative("event sequence", self.sequence)
        _ascii("event_kind", self.event_kind)
        _positive("event amount", self.amount)
        _sha256("identity_sha256", self.identity_sha256, optional=True)
        if not isinstance(self.snapshot, BudgetSnapshot):
            raise TypeError("snapshot must be a BudgetSnapshot")
        _sha256(
            "prior_event_sha256",
            self.prior_event_sha256,
            optional=True,
        )
        if self.sequence == 0 and self.prior_event_sha256 is not None:
            raise A2BudgetError("first budget event cannot name a predecessor")
        if self.sequence > 0 and self.prior_event_sha256 is None:
            raise A2BudgetError("later budget event requires a predecessor")


@dataclass(frozen=True, slots=True)
class BudgetLedger:
    profile_id: str
    method_id: str
    family_id: str
    group_id: str
    case_id: str
    attempt_id: str
    start_wall_ns: int
    start_core_ns: int
    final_snapshot: BudgetSnapshot
    events: tuple[BudgetEvent, ...]
    stop_code: str
    stop_dimension: str | None
    exceeded_dimensions: tuple[str, ...]
    verified_incumbent_sha256: str | None
    event_chain_head_sha256: str | None
    version: int = BUDGET_VERSION
    schema: str = BUDGET_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != BUDGET_SCHEMA or self.version != BUDGET_VERSION:
            raise A2BudgetError("unsupported budget ledger schema or version")
        for name in (
            "profile_id",
            "method_id",
            "family_id",
            "group_id",
            "case_id",
            "attempt_id",
            "stop_code",
        ):
            _ascii(name, getattr(self, name))
        for name in ("start_wall_ns", "start_core_ns"):
            _nonnegative(name, getattr(self, name))
        if not isinstance(self.final_snapshot, BudgetSnapshot):
            raise TypeError("final_snapshot must be a BudgetSnapshot")
        if not isinstance(self.events, tuple):
            raise TypeError("events must be a tuple")
        prior = None
        for index, event in enumerate(self.events):
            if not isinstance(event, BudgetEvent):
                raise TypeError("events must contain BudgetEvent objects")
            if event.sequence != index:
                raise A2BudgetError("budget event sequence is not contiguous")
            if event.prior_event_sha256 != prior:
                raise A2BudgetError("budget event hash chain is broken")
            prior = budget_event_sha256(event)
        if self.event_chain_head_sha256 != prior:
            raise A2BudgetError("budget event-chain head is inconsistent")
        if self.stop_code == "completed":
            if self.stop_dimension is not None or self.exceeded_dimensions:
                raise A2BudgetError("completed ledger contains a cap failure")
        else:
            if self.stop_code not in {"memory-cap", "wall-cap", "work-cap"}:
                raise A2BudgetError("budget stop_code is invalid")
            if self.stop_dimension not in BUDGET_DIMENSIONS:
                raise A2BudgetError("budget stop_dimension is invalid")
            if not self.exceeded_dimensions or self.exceeded_dimensions != tuple(
                dimension
                for dimension in BUDGET_DIMENSIONS
                if dimension in set(self.exceeded_dimensions)
            ):
                raise A2BudgetError(
                    "exceeded_dimensions must be canonical and nonempty"
                )
        _sha256(
            "verified_incumbent_sha256",
            self.verified_incumbent_sha256,
            optional=True,
        )


def budget_caps_record(caps: BudgetCaps) -> dict[str, object]:
    return {
        "profile_id": caps.profile_id,
        **{name: getattr(caps, name) for name in BUDGET_DIMENSIONS},
    }


def budget_snapshot_record(snapshot: BudgetSnapshot) -> dict[str, int]:
    return {name: getattr(snapshot, name) for name in BUDGET_DIMENSIONS}


def budget_event_record(event: BudgetEvent) -> dict[str, object]:
    return {
        "sequence": event.sequence,
        "event_kind": event.event_kind,
        "amount": event.amount,
        "identity_sha256": event.identity_sha256,
        "snapshot": budget_snapshot_record(event.snapshot),
        "prior_event_sha256": event.prior_event_sha256,
    }


def budget_event_sha256(event: BudgetEvent) -> str:
    return hashlib.sha256(_canonical_bytes(budget_event_record(event))).hexdigest()


def budget_ledger_record(ledger: BudgetLedger) -> dict[str, object]:
    return {
        "schema": ledger.schema,
        "version": ledger.version,
        "profile_id": ledger.profile_id,
        "method_id": ledger.method_id,
        "family_id": ledger.family_id,
        "group_id": ledger.group_id,
        "case_id": ledger.case_id,
        "attempt_id": ledger.attempt_id,
        "start_wall_ns": ledger.start_wall_ns,
        "start_core_ns": ledger.start_core_ns,
        "final_snapshot": budget_snapshot_record(ledger.final_snapshot),
        "events": [budget_event_record(item) for item in ledger.events],
        "stop_code": ledger.stop_code,
        "stop_dimension": ledger.stop_dimension,
        "exceeded_dimensions": list(ledger.exceeded_dimensions),
        "verified_incumbent_sha256": ledger.verified_incumbent_sha256,
        "event_chain_head_sha256": ledger.event_chain_head_sha256,
    }


def encode_budget_ledger_bytes(ledger: BudgetLedger) -> bytes:
    return _canonical_bytes(budget_ledger_record(ledger))


def budget_ledger_sha256(ledger: BudgetLedger) -> str:
    return hashlib.sha256(encode_budget_ledger_bytes(ledger)).hexdigest()


class BudgetAccountant:
    """Cooperative accounting with exact discrete-cap admission.

    A discrete event is admitted when its resulting count is at most the cap.
    A later event that would exceed the cap is rejected before the underlying
    work is invoked.  Continuous time and memory caps trip when an observed
    value is greater than or equal to its cap.
    """

    def __init__(
        self,
        *,
        caps: BudgetCaps,
        method_id: str,
        family_id: str,
        group_id: str,
        case_id: str,
        attempt_id: str,
        wall_clock_ns: Callable[[], int],
        core_clock_ns: Callable[[], int],
        peak_rss_probe_bytes: Callable[[], int],
    ) -> None:
        if not isinstance(caps, BudgetCaps):
            raise TypeError("caps must be BudgetCaps")
        for name, value in (
            ("method_id", method_id),
            ("family_id", family_id),
            ("group_id", group_id),
            ("case_id", case_id),
            ("attempt_id", attempt_id),
        ):
            _ascii(name, value)
        for name, function in (
            ("wall_clock_ns", wall_clock_ns),
            ("core_clock_ns", core_clock_ns),
            ("peak_rss_probe_bytes", peak_rss_probe_bytes),
        ):
            if not callable(function):
                raise TypeError(f"{name} must be callable")
        self._caps = caps
        self._method_id = method_id
        self._family_id = family_id
        self._group_id = group_id
        self._case_id = case_id
        self._attempt_id = attempt_id
        self._wall_clock_ns = wall_clock_ns
        self._core_clock_ns = core_clock_ns
        self._peak_rss_probe_bytes = peak_rss_probe_bytes
        self._start_wall_ns = self._read_nonnegative(
            "initial wall clock", wall_clock_ns
        )
        self._start_core_ns = self._read_nonnegative(
            "initial core clock", core_clock_ns
        )
        initial_memory = self._read_nonnegative(
            "initial peak RSS", peak_rss_probe_bytes
        )
        self._snapshot = BudgetSnapshot(
            core_time_ns=0,
            wall_time_ns=0,
            peak_RSS_bytes=initial_memory,
            verifier_calls=0,
            tree_candidates=0,
            complete_schedule_candidates=0,
            solver_queries=0,
            persistent_state_bytes=0,
        )
        self._events: list[BudgetEvent] = []
        self._tree_states: dict[str, bytes] = {}
        self._stop_code: str | None = None
        self._stop_dimension: str | None = None
        self._exceeded_dimensions: tuple[str, ...] = ()

    @staticmethod
    def _read_nonnegative(name: str, function: Callable[[], int]) -> int:
        value = function()
        _nonnegative(name, value)
        return value

    def _raise_if_stopped(self) -> None:
        if self._stop_code is None:
            return
        assert self._stop_dimension is not None
        raise BudgetExceeded(
            stop_code=self._stop_code,
            primary_dimension=self._stop_dimension,
            exceeded_dimensions=self._exceeded_dimensions,
        )

    def _set_stop(self, dimensions: tuple[str, ...]) -> None:
        if self._stop_code is not None:
            return
        dimension_set = set(dimensions)
        canonical = tuple(name for name in BUDGET_DIMENSIONS if name in dimension_set)
        if not canonical:
            raise A2BudgetError("cannot stop without an exceeded dimension")
        primary = next(
            (
                name
                for name in (*CONTINUOUS_CAP_PRIORITY, *WORK_DIMENSIONS)
                if name in dimension_set
            ),
            None,
        )
        assert primary is not None
        if primary == "peak_RSS_bytes":
            code = "memory-cap"
        elif primary == "wall_time_ns":
            code = "wall-cap"
        else:
            code = "work-cap"
        self._stop_code = code
        self._stop_dimension = primary
        self._exceeded_dimensions = canonical

    def _sample(self, *, enforce: bool) -> BudgetSnapshot:
        wall_now = self._read_nonnegative("wall clock", self._wall_clock_ns)
        core_now = self._read_nonnegative("core clock", self._core_clock_ns)
        memory_now = self._read_nonnegative("peak RSS", self._peak_rss_probe_bytes)
        if wall_now < self._start_wall_ns or core_now < self._start_core_ns:
            raise A2BudgetError("budget clocks moved backwards")
        wall_elapsed = wall_now - self._start_wall_ns
        core_elapsed = core_now - self._start_core_ns
        if (
            wall_elapsed < self._snapshot.wall_time_ns
            or core_elapsed < self._snapshot.core_time_ns
        ):
            raise A2BudgetError("budget elapsed time moved backwards")
        self._snapshot = BudgetSnapshot(
            core_time_ns=core_elapsed,
            wall_time_ns=wall_elapsed,
            peak_RSS_bytes=max(self._snapshot.peak_RSS_bytes, memory_now),
            verifier_calls=self._snapshot.verifier_calls,
            tree_candidates=self._snapshot.tree_candidates,
            complete_schedule_candidates=(self._snapshot.complete_schedule_candidates),
            solver_queries=self._snapshot.solver_queries,
            persistent_state_bytes=self._snapshot.persistent_state_bytes,
        )
        exceeded = tuple(
            name
            for name in CONTINUOUS_CAP_PRIORITY
            if getattr(self._snapshot, name) >= getattr(self._caps, name)
        )
        if enforce and exceeded:
            self._set_stop(exceeded)
            self._raise_if_stopped()
        return self._snapshot

    def sample(self) -> BudgetSnapshot:
        self._raise_if_stopped()
        return self._sample(enforce=True)

    def _record(
        self,
        *,
        event_kind: str,
        amount: int,
        identity_sha256: str | None,
    ) -> None:
        prior = None if not self._events else budget_event_sha256(self._events[-1])
        self._events.append(
            BudgetEvent(
                sequence=len(self._events),
                event_kind=event_kind,
                amount=amount,
                identity_sha256=identity_sha256,
                snapshot=self._snapshot,
                prior_event_sha256=prior,
            )
        )

    def _charge_discrete(
        self,
        dimension: str,
        *,
        amount: int = 1,
        identity_sha256: str | None = None,
    ) -> None:
        if dimension not in WORK_DIMENSIONS[:-1]:
            raise A2BudgetError("dimension is not a cumulative work counter")
        _positive("charge amount", amount)
        self.sample()
        proposed = getattr(self._snapshot, dimension) + amount
        if proposed > getattr(self._caps, dimension):
            self._set_stop((dimension,))
            self._raise_if_stopped()
        values = {name: getattr(self._snapshot, name) for name in BUDGET_DIMENSIONS}
        values[dimension] = proposed
        self._snapshot = BudgetSnapshot(**values)
        self._record(
            event_kind=dimension,
            amount=amount,
            identity_sha256=identity_sha256,
        )

    def charge_verifier_call(self) -> None:
        self._charge_discrete("verifier_calls")

    def run_verifier(self, function: Callable[..., T], *args, **kwargs) -> T:
        if not callable(function):
            raise TypeError("verifier must be callable")
        self.charge_verifier_call()
        return function(*args, **kwargs)

    def observe_tree_candidate(self, canonical_state: bytes) -> bool:
        if not isinstance(canonical_state, bytes) or not canonical_state:
            raise A2BudgetError("tree candidate state must be nonempty canonical bytes")
        digest = hashlib.sha256(canonical_state).hexdigest()
        prior = self._tree_states.get(digest)
        if prior is not None:
            if prior != canonical_state:
                raise A2BudgetError("tree-candidate digest collision")
            self.sample()
            return False
        self._charge_discrete("tree_candidates", identity_sha256=digest)
        self._tree_states[digest] = canonical_state
        return True

    def charge_complete_schedule(self, canonical_schedule: bytes) -> None:
        if not isinstance(canonical_schedule, bytes) or not canonical_schedule:
            raise A2BudgetError("complete schedule must be nonempty bytes")
        self._charge_discrete(
            "complete_schedule_candidates",
            identity_sha256=hashlib.sha256(canonical_schedule).hexdigest(),
        )

    def charge_solver_query(self, query: bytes) -> None:
        if not isinstance(query, bytes) or not query:
            raise A2BudgetError("solver query must be nonempty bytes")
        self._charge_discrete(
            "solver_queries",
            identity_sha256=hashlib.sha256(query).hexdigest(),
        )

    def observe_persistent_state(self, size_bytes: int) -> None:
        _nonnegative("persistent state bytes", size_bytes)
        self.sample()
        high_water = max(self._snapshot.persistent_state_bytes, size_bytes)
        if high_water > self._caps.persistent_state_bytes:
            self._set_stop(("persistent_state_bytes",))
            self._raise_if_stopped()
        if high_water == self._snapshot.persistent_state_bytes:
            return
        amount = high_water - self._snapshot.persistent_state_bytes
        values = {name: getattr(self._snapshot, name) for name in BUDGET_DIMENSIONS}
        values["persistent_state_bytes"] = high_water
        self._snapshot = BudgetSnapshot(**values)
        self._record(
            event_kind="persistent_state_bytes",
            amount=amount,
            identity_sha256=None,
        )

    def finalize(
        self,
        *,
        verified_incumbent_sha256: str | None = None,
    ) -> BudgetLedger:
        _sha256(
            "verified_incumbent_sha256",
            verified_incumbent_sha256,
            optional=True,
        )
        if self._stop_code is None:
            try:
                self._sample(enforce=True)
            except BudgetExceeded:
                pass
        else:
            self._sample(enforce=False)
        stop_code = self._stop_code or "completed"
        head = None if not self._events else budget_event_sha256(self._events[-1])
        return BudgetLedger(
            profile_id=self._caps.profile_id,
            method_id=self._method_id,
            family_id=self._family_id,
            group_id=self._group_id,
            case_id=self._case_id,
            attempt_id=self._attempt_id,
            start_wall_ns=self._start_wall_ns,
            start_core_ns=self._start_core_ns,
            final_snapshot=self._snapshot,
            events=tuple(self._events),
            stop_code=stop_code,
            stop_dimension=self._stop_dimension,
            exceeded_dimensions=self._exceeded_dimensions,
            verified_incumbent_sha256=verified_incumbent_sha256,
            event_chain_head_sha256=head,
        )
