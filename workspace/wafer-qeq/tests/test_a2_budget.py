from __future__ import annotations

from dataclasses import replace
import hashlib

import pytest

from waferqeq_compiler.a2_budget import (
    A2BudgetError,
    BudgetAccountant,
    BudgetCaps,
    BudgetExceeded,
    BudgetLedger,
    budget_event_sha256,
    budget_ledger_sha256,
    encode_budget_ledger_bytes,
)


class FakeResources:
    def __init__(self) -> None:
        self.wall_ns = 100
        self.core_ns = 200
        self.peak_rss_bytes = 10

    def wall(self) -> int:
        return self.wall_ns

    def core(self) -> int:
        return self.core_ns

    def memory(self) -> int:
        return self.peak_rss_bytes


def _caps(**updates) -> BudgetCaps:
    values = {
        "profile_id": "synthetic-budget",
        "core_time_ns": 1_000,
        "wall_time_ns": 1_000,
        "peak_RSS_bytes": 1_000,
        "verifier_calls": 2,
        "tree_candidates": 2,
        "complete_schedule_candidates": 2,
        "solver_queries": 2,
        "persistent_state_bytes": 1_000,
    }
    values.update(updates)
    return BudgetCaps(**values)


def _accountant(resources: FakeResources, **caps) -> BudgetAccountant:
    return BudgetAccountant(
        caps=_caps(**caps),
        method_id="synthetic-method",
        family_id="chemistry-derived",
        group_id="group-0",
        case_id="case-0",
        attempt_id="attempt-0",
        wall_clock_ns=resources.wall,
        core_clock_ns=resources.core,
        peak_rss_probe_bytes=resources.memory,
    )


def test_discrete_cap_allows_exact_budget_then_rejects_before_work() -> None:
    resources = FakeResources()
    meter = _accountant(resources, verifier_calls=2)
    calls = []

    def verifier():
        calls.append("called")
        return True

    assert meter.run_verifier(verifier)
    assert meter.run_verifier(verifier)
    with pytest.raises(BudgetExceeded) as raised:
        meter.run_verifier(verifier)
    assert raised.value.stop_code == "work-cap"
    assert raised.value.primary_dimension == "verifier_calls"
    assert calls == ["called", "called"]
    ledger = meter.finalize()
    assert ledger.final_snapshot.verifier_calls == 2
    assert ledger.stop_code == "work-cap"


def test_verifier_exception_is_still_charged() -> None:
    resources = FakeResources()
    meter = _accountant(resources)

    def broken():
        raise RuntimeError("synthetic failure")

    with pytest.raises(RuntimeError, match="synthetic"):
        meter.run_verifier(broken)
    assert meter.finalize().final_snapshot.verifier_calls == 1


def test_simultaneous_continuous_caps_have_frozen_priority() -> None:
    resources = FakeResources()
    meter = _accountant(
        resources,
        wall_time_ns=10,
        core_time_ns=10,
        peak_RSS_bytes=20,
    )
    resources.wall_ns += 10
    resources.core_ns += 10
    resources.peak_rss_bytes = 20
    with pytest.raises(BudgetExceeded) as raised:
        meter.sample()
    assert raised.value.stop_code == "memory-cap"
    assert raised.value.primary_dimension == "peak_RSS_bytes"
    assert raised.value.exceeded_dimensions == (
        "core_time_ns",
        "wall_time_ns",
        "peak_RSS_bytes",
    )


def test_finalize_retains_a_continuous_cap_failure_ledger() -> None:
    resources = FakeResources()
    meter = _accountant(resources, wall_time_ns=10)
    resources.wall_ns += 10
    ledger = meter.finalize()
    assert ledger.stop_code == "wall-cap"
    assert ledger.stop_dimension == "wall_time_ns"
    assert ledger.final_snapshot.wall_time_ns == 10


def test_unique_tree_candidates_and_schedule_queries_are_charged() -> None:
    resources = FakeResources()
    meter = _accountant(resources)
    assert meter.observe_tree_candidate(b"tree-a")
    assert not meter.observe_tree_candidate(b"tree-a")
    assert meter.observe_tree_candidate(b"tree-b")
    meter.charge_complete_schedule(b"schedule-a")
    meter.charge_solver_query(b"query-a")
    ledger = meter.finalize(
        verified_incumbent_sha256=hashlib.sha256(b"schedule-a").hexdigest()
    )
    snapshot = ledger.final_snapshot
    assert snapshot.tree_candidates == 2
    assert snapshot.complete_schedule_candidates == 1
    assert snapshot.solver_queries == 1
    assert len(ledger.events) == 4


def test_persistent_state_is_high_water_not_cumulative() -> None:
    resources = FakeResources()
    meter = _accountant(resources, persistent_state_bytes=100)
    meter.observe_persistent_state(40)
    meter.observe_persistent_state(20)
    meter.observe_persistent_state(100)
    assert meter.finalize().final_snapshot.persistent_state_bytes == 100
    other = _accountant(resources, persistent_state_bytes=100)
    with pytest.raises(BudgetExceeded) as raised:
        other.observe_persistent_state(101)
    assert raised.value.primary_dimension == "persistent_state_bytes"


def test_clocks_cannot_move_backwards() -> None:
    resources = FakeResources()
    meter = _accountant(resources)
    resources.wall_ns -= 1
    with pytest.raises(A2BudgetError, match="backwards"):
        meter.sample()


def test_ledger_hash_chain_detects_transplant_and_is_deterministic() -> None:
    first_resources = FakeResources()
    first = _accountant(first_resources)
    first.charge_verifier_call()
    first.observe_tree_candidate(b"tree")
    first_ledger = first.finalize()

    second_resources = FakeResources()
    second = _accountant(second_resources)
    second.charge_verifier_call()
    second.observe_tree_candidate(b"tree")
    second_ledger = second.finalize()

    assert first_ledger == second_ledger
    assert budget_ledger_sha256(first_ledger) == budget_ledger_sha256(second_ledger)
    assert encode_budget_ledger_bytes(first_ledger).startswith(b"{")

    second_event = first_ledger.events[1]
    broken_event = replace(second_event, prior_event_sha256="f" * 64)
    with pytest.raises(A2BudgetError, match="hash chain"):
        replace(
            first_ledger,
            events=(first_ledger.events[0], broken_event),
        )
    assert first_ledger.event_chain_head_sha256 == budget_event_sha256(
        first_ledger.events[-1]
    )


def test_completed_ledger_cannot_claim_a_cap_failure() -> None:
    resources = FakeResources()
    ledger = _accountant(resources).finalize()
    assert isinstance(ledger, BudgetLedger)
    with pytest.raises(A2BudgetError, match="completed"):
        replace(
            ledger,
            stop_dimension="wall_time_ns",
            exceeded_dimensions=("wall_time_ns",),
        )
