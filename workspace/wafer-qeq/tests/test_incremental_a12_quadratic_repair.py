from __future__ import annotations

from dataclasses import replace

import pytest

import waferqeq_compiler.incremental_a12 as a12_module
from waferqeq_compiler.frontier import TreeOperation
from waferqeq_compiler.incremental_a12 import (
    ActiveLinkIndexA12,
    AdmissionMatchA12,
    AdmissionRequestA12,
    InjectedAdmissionPolicyA12,
    LinkReadyIndexA12,
    attempt_prepared_fixed_tree_horizon_a12,
    prepare_fixed_tree_problem_a12,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
)
from waferqeq_compiler.packing import PackingLimits


def _chain_problem(size: int):
    workload = WorkloadIR(
        MeshSpec(size + 1, 1),
        (ValueDemand(0, 0, (0, size), 1),),
        f"a12-q1-q2-chain-{size}",
    )
    trees = (
        MulticastTree(
            0,
            0,
            (0, size),
            tuple((pe, pe + 1) for pe in range(size)),
        ),
    )
    profile = AbstractProfile(
        profile_id=f"a12-q1-q2-chain-{size}",
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1_000_000,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )
    return workload, trees, profile


def _first_candidate_admission() -> InjectedAdmissionPolicyA12:
    """Development-only injection for the one-active-link chain family."""

    def selector(request: AdmissionRequestA12):
        if not request.candidates:
            return ()
        if len(request.candidates) != 1:
            raise AssertionError("chain family exposed multiple active links")
        return (
            AdmissionMatchA12(
                candidate_id=request.candidates[0].candidate_id,
                sender_resource="send0",
                receiver_resource="recv0",
            ),
        )

    return InjectedAdmissionPolicyA12(
        policy_id="a12-test:first-candidate-development-only",
        selector=selector,
    )


class _IterationCountingTuple(tuple):
    def __new__(cls, values):
        instance = super().__new__(cls, values)
        instance.indexed_read_count = 0
        instance.iteration_count = 0
        return instance

    def __iter__(self):
        self.iteration_count += 1
        return super().__iter__()

    def __getitem__(self, index):
        result = super().__getitem__(index)
        if isinstance(index, slice):
            self.indexed_read_count += len(result)
        else:
            self.indexed_read_count += 1
        return result


def test_prepared_link_spans_are_complete_and_avoid_owner_wide_scans() -> None:
    size = 64
    workload, trees, profile = _chain_problem(size)
    prepared = prepare_fixed_tree_problem_a12(workload, trees, profile)

    assert prepared.links == tuple((pe, pe + 1) for pe in range(size))
    assert prepared.link_offsets == tuple(range(size + 1))
    assert prepared.operation_ids_by_link == tuple(range(size))
    assert prepared.link_ordinals_by_operation == tuple(range(size))
    assert prepared.ready_class_offsets_by_link == tuple(range(size + 1))
    assert prepared.ready_class_ordinals_by_operation == tuple(range(size))

    counted_operations = _IterationCountingTuple(prepared.operations)
    counted_prepared = replace(prepared, operations=counted_operations)
    counted_operations.indexed_read_count = 0
    counted_operations.iteration_count = 0
    indexes = tuple(
        LinkReadyIndexA12.from_prepared(
            counted_prepared,
            link_ordinal=link_ordinal,
        )
        for link_ordinal in range(size)
    )

    assert counted_operations.iteration_count == 0
    assert counted_operations.indexed_read_count == 4 * size
    assert tuple(index.member_operation_ids for index in indexes) == tuple(
        (operation_id,) for operation_id in range(size)
    )
    assert sum(len(index.member_operation_ids) for index in indexes) == size


def test_prepared_span_mutations_fail_closed() -> None:
    workload, trees, profile = _chain_problem(4)
    prepared = prepare_fixed_tree_problem_a12(workload, trees, profile)

    with pytest.raises(ValueError, match="do not partition"):
        replace(
            prepared,
            operation_ids_by_link=(0, 0, 2, 3),
        )

    with pytest.raises(ValueError, match="belongs to another link"):
        replace(
            prepared,
            operation_ids_by_link=(1, 0, 2, 3),
        )

    with pytest.raises(ValueError, match="link ordinal is inconsistent"):
        replace(
            prepared,
            link_ordinals_by_operation=(1, 0, 2, 3),
        )

    with pytest.raises(ValueError, match="ready-class ordinal is inconsistent"):
        replace(
            prepared,
            ready_class_ordinals_by_operation=(1, 0, 2, 3),
        )


def test_active_link_index_enumerates_only_live_ordinals(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    links = tuple((pe, pe + 1) for pe in range(32))
    active = ActiveLinkIndexA12(links)
    select_call_count = 0
    original_select = a12_module._Fenwick.select

    def counted_select(fenwick, rank: int) -> int:
        nonlocal select_call_count
        select_call_count += 1
        return original_select(fenwick, rank)

    monkeypatch.setattr(a12_module._Fenwick, "select", counted_select)

    for ordinal in (29, 2, 17):
        active.activate_ordinal(ordinal)
    assert active.active_count == 3
    assert active.active_ordinals() == (2, 17, 29)
    assert select_call_count == 3

    with pytest.raises(ValueError, match="already active"):
        active.activate_ordinal(17)
    with pytest.raises(ValueError, match="not active"):
        active.deactivate_ordinal(9)

    active.deactivate_ordinal(17)
    before = select_call_count
    assert active.active_links() == (links[2], links[29])
    assert select_call_count - before == 2
    active.deactivate_ordinal(2)
    active.deactivate_ordinal(29)
    active.assert_empty()


def test_chain_growth_has_linear_partition_and_active_visit_counts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_ready_init = LinkReadyIndexA12.__init__
    original_active_ordinals = ActiveLinkIndexA12.active_ordinals
    current: dict[str, int] = {}

    def counted_ready_init(ready_index, *args, **kwargs) -> None:
        member_ids = kwargs.get("member_operation_ids")
        if member_ids is None:
            current["unpartitioned_constructions"] += 1
        else:
            current["prepared_member_visits"] += len(member_ids)
        current["ready_index_constructions"] += 1
        original_ready_init(ready_index, *args, **kwargs)

    def counted_active_ordinals(active_index) -> tuple[int, ...]:
        result = original_active_ordinals(active_index)
        current["active_frontier_calls"] += 1
        current["active_frontier_visits"] += len(result)
        current["maximum_active_width"] = max(
            current["maximum_active_width"],
            len(result),
        )
        return result

    monkeypatch.setattr(LinkReadyIndexA12, "__init__", counted_ready_init)
    monkeypatch.setattr(
        ActiveLinkIndexA12,
        "active_ordinals",
        counted_active_ordinals,
    )

    records: list[dict[str, int]] = []
    for size in (64, 128, 256, 512):
        current.clear()
        current.update(
            unpartitioned_constructions=0,
            prepared_member_visits=0,
            ready_index_constructions=0,
            active_frontier_calls=0,
            active_frontier_visits=0,
            maximum_active_width=0,
        )
        workload, trees, profile = _chain_problem(size)
        prepared = prepare_fixed_tree_problem_a12(workload, trees, profile)
        attempt = attempt_prepared_fixed_tree_horizon_a12(
            prepared,
            horizon=size,
            admission=_first_candidate_admission(),
        )

        assert attempt.status == "feasible"
        assert attempt.verification is not None
        assert attempt.schedule is not None
        assert len(attempt.schedule.batches) == size
        assert attempt.audit.matching_remediation_implemented is False
        assert attempt.audit.frozen_counter_ledger_claimed is False
        records.append({"size": size, **current})

    for record in records:
        size = record["size"]
        assert record["unpartitioned_constructions"] == 0
        assert record["prepared_member_visits"] == size
        assert record["ready_index_constructions"] == size
        assert record["active_frontier_calls"] == size
        assert record["active_frontier_visits"] == size
        assert record["maximum_active_width"] == 1

    for first, second in zip(records, records[1:]):
        assert second["size"] == 2 * first["size"]
        for field in (
            "prepared_member_visits",
            "ready_index_constructions",
            "active_frontier_calls",
            "active_frontier_visits",
        ):
            assert second[field] == 2 * first[field]


def _unit_profile(label: str, *, capacity: int = 1) -> AbstractProfile:
    return AbstractProfile(
        profile_id=label,
        slots_per_epoch=1,
        max_batch_words=capacity,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1_000_000,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )


def _same_link_problem(operation_count: int):
    demands = tuple(
        ValueDemand(value_id, 0, (0, 1), 1) for value_id in range(operation_count)
    )
    trees = tuple(
        MulticastTree(value_id, 0, (0, 1), ((0, 1),))
        for value_id in range(operation_count)
    )
    workload = WorkloadIR(
        MeshSpec(2, 1),
        demands,
        f"a12-q1-same-link-{operation_count}",
    )
    return (
        workload,
        trees,
        _unit_profile(f"a12-q1-same-link-{operation_count}"),
    )


def _grid_problem(link_count: int, *, copies_per_link: int = 2):
    side = 32
    mesh = MeshSpec(side, side)
    grid_links = tuple(
        sorted(
            [
                (mesh.rank(x, y), mesh.rank(x + 1, y))
                for y in range(side)
                for x in range(side - 1)
            ]
            + [
                (mesh.rank(x, y), mesh.rank(x, y + 1))
                for y in range(side - 1)
                for x in range(side)
            ]
        )
    )[:link_count]
    demands: list[ValueDemand] = []
    trees: list[MulticastTree] = []
    for sender, receiver in grid_links:
        for _ in range(copies_per_link):
            value_id = len(demands)
            terminals = tuple(sorted((sender, receiver)))
            demands.append(ValueDemand(value_id, sender, terminals, 1))
            trees.append(
                MulticastTree(
                    value_id,
                    sender,
                    terminals,
                    ((sender, receiver),),
                )
            )
    workload = WorkloadIR(
        mesh,
        tuple(demands),
        f"a12-q1-grid-{link_count}-{copies_per_link}",
    )
    return (
        workload,
        tuple(trees),
        _unit_profile(f"a12-q1-grid-{link_count}-{copies_per_link}"),
    )


def _prepared_index_read_record(problem) -> dict[str, int]:
    workload, trees, profile = problem
    prepared = prepare_fixed_tree_problem_a12(workload, trees, profile)
    counted_operations = _IterationCountingTuple(prepared.operations)
    counted_prepared = replace(prepared, operations=counted_operations)
    counted_operations.indexed_read_count = 0
    counted_operations.iteration_count = 0
    indexes = tuple(
        LinkReadyIndexA12.from_prepared(
            counted_prepared,
            link_ordinal=link_ordinal,
        )
        for link_ordinal in range(len(prepared.links))
    )
    return {
        "indexed_reads": counted_operations.indexed_read_count,
        "iterations": counted_operations.iteration_count,
        "link_count": len(indexes),
        "member_count": sum(len(index.member_operation_ids) for index in indexes),
        "operation_count": len(prepared.operations),
    }


def test_same_link_and_grid_owner_read_growth_is_exactly_linear() -> None:
    for family in (_same_link_problem, _grid_problem):
        records = tuple(
            _prepared_index_read_record(family(size)) for size in (32, 64, 128)
        )
        for record in records:
            assert record["iterations"] == 0
            assert record["indexed_reads"] == 4 * record["operation_count"]
            assert record["member_count"] == record["operation_count"]
        for first, second in zip(records, records[1:]):
            assert second["operation_count"] == 2 * first["operation_count"]
            assert second["indexed_reads"] == 2 * first["indexed_reads"]
            assert second["member_count"] == 2 * first["member_count"]


def test_parent_csr_deadline_and_digest_tampering_fail_closed() -> None:
    workload, trees, profile = _chain_problem(4)
    prepared = prepare_fixed_tree_problem_a12(workload, trees, profile)

    with pytest.raises(ValueError, match="parents_by_operation differs"):
        replace(prepared, parents_by_operation=(None, None, None, None))
    with pytest.raises(ValueError, match="CSR disagrees"):
        replace(prepared, child_ids=(2, 1, 3))
    with pytest.raises(ValueError, match="do not partition"):
        replace(
            prepared,
            deadline_operation_ids=((0,), (0,), (2,), (3,)),
        )
    with pytest.raises(ValueError, match="deadline count is inconsistent"):
        replace(prepared, deadline_initial_counts=(2, 1, 1, 1))

    same_workload, same_trees, same_profile = _same_link_problem(4)
    same_link = prepare_fixed_tree_problem_a12(
        same_workload,
        same_trees,
        same_profile,
    )
    with pytest.raises(ValueError, match="deadline membership is not canonical"):
        replace(same_link, deadline_operation_ids=((3, 2, 1, 0),))

    with pytest.raises(ValueError, match="does not bind its facts"):
        replace(prepared, prepared_problem_sha256="0" * 64)
    changed_operation = replace(
        prepared.operations[0],
        remaining_tail_epochs=prepared.operations[0].remaining_tail_epochs + 1,
    )
    with pytest.raises(ValueError, match="does not bind its facts"):
        replace(
            prepared,
            operations=(changed_operation, *prepared.operations[1:]),
        )


def test_prepared_digest_exactly_binds_every_structural_array() -> None:
    workload, trees, profile = _chain_problem(4)
    prepared = prepare_fixed_tree_problem_a12(workload, trees, profile)
    expected_fields = (
        "operations",
        "links",
        "link_offsets",
        "operation_ids_by_link",
        "link_ordinals_by_operation",
        "links_by_operation",
        "payloads_by_operation",
        "deadlines_by_operation",
        "deadline_ordinals_by_operation",
        "parents_by_operation",
        "values_by_operation",
        "keys_by_operation",
        "child_offsets",
        "child_ids",
        "initial_unscheduled_child_counts",
        "initial_leaf_operation_ids",
        "deadline_values",
        "deadline_initial_counts",
        "deadline_operation_ids",
        "ready_classes",
        "ready_class_offsets_by_link",
        "ready_class_ordinals_by_operation",
        "preflight",
        "workload_sha256",
        "tree_set_sha256",
        "abstract_profile_sha256",
        "algorithm",
        "scope",
    )
    assert a12_module._PREPARED_DIGEST_FIELDS == expected_fields
    values = {field: getattr(prepared, field) for field in expected_fields}
    assert (
        a12_module._prepared_problem_sha256_from_values(values)
        == prepared.prepared_problem_sha256
    )
    structural_arrays = expected_fields[:22]
    for field in structural_arrays:
        tampered = dict(values)
        tampered[field] = (*tampered[field], 999_999)
        assert (
            a12_module._prepared_problem_sha256_from_values(tampered)
            != prepared.prepared_problem_sha256
        )


class _PayloadAccessCountingDict(dict):
    def __init__(self, values) -> None:
        super().__init__(values)
        self.domain_visit_count = 0
        self.indexed_read_count = 0
        self.write_count = 0

    def __iter__(self):
        self.domain_visit_count += len(self)
        return super().__iter__()

    def items(self):
        self.domain_visit_count += len(self)
        return super().items()

    def keys(self):
        self.domain_visit_count += len(self)
        return super().keys()

    def values(self):
        self.domain_visit_count += len(self)
        return super().values()

    def __getitem__(self, key):
        self.indexed_read_count += 1
        return super().__getitem__(key)

    def __setitem__(self, key, value) -> None:
        self.write_count += 1
        super().__setitem__(key, value)


def _distinct_payload_operations(size: int) -> tuple[TreeOperation, ...]:
    return tuple(
        TreeOperation(
            operation_id=operation_id,
            value_id=operation_id,
            sender_pe=0,
            receiver_pe=1,
            payload_words=operation_id + 1,
            parent_operation_id=None,
            earliest_epoch=0,
            remaining_tail_epochs=0,
        )
        for operation_id in range(size)
    )


def test_distinct_payload_decrement_growth_has_no_domain_rescans() -> None:
    limits = PackingLimits(
        max_exact_capacity_words=4096,
        max_exact_items=4096,
        max_exact_transitions=4_194_304,
    )
    records: list[dict[str, int]] = []
    for size in (64, 128, 256, 512):
        operations = _distinct_payload_operations(size)
        index = LinkReadyIndexA12(
            operations,
            link=(0, 1),
            capacity_words=size,
        )
        payload_counts = _PayloadAccessCountingDict(index._payload_counts)
        index._payload_counts = payload_counts
        for operation_id in range(size):
            index.insert(operation_id)
        for operation_id in range(size):
            facts = index.logical_facts(limits)
            assert facts.item_count == size - operation_id
            assert facts.payload_gcd_words == (size if operation_id == size - 1 else 1)
            index.remove(operation_id)
        empty_facts = index.logical_facts(limits)
        assert empty_facts.item_count == 0
        assert empty_facts.payload_gcd_words == 1
        assert index.active_payload_count == 0
        records.append(
            {
                "size": size,
                "domain_visits": payload_counts.domain_visit_count,
                "indexed_reads": payload_counts.indexed_read_count,
                "writes": payload_counts.write_count,
            }
        )

    for record in records:
        assert record["domain_visits"] == 0
        assert record["indexed_reads"] == 2 * record["size"]
        assert record["writes"] == 2 * record["size"]
    for first, second in zip(records, records[1:]):
        assert second["indexed_reads"] == 2 * first["indexed_reads"]
        assert second["writes"] == 2 * first["writes"]


def test_exact_decision_computes_logical_facts_once_and_visits_active_payloads(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    operations = _distinct_payload_operations(3)
    index = LinkReadyIndexA12(
        operations,
        link=(0, 1),
        capacity_words=4,
    )
    for operation_id in range(3):
        index.insert(operation_id)
    original_logical_facts = LinkReadyIndexA12.logical_facts
    logical_fact_calls = 0

    def counted_logical_facts(ready_index, limits):
        nonlocal logical_fact_calls
        logical_fact_calls += 1
        return original_logical_facts(ready_index, limits)

    monkeypatch.setattr(
        LinkReadyIndexA12,
        "logical_facts",
        counted_logical_facts,
    )
    first = index.packing_decision(epoch=0)
    assert first.view is not None
    assert first.view.per_payload_limits == ((1, 4), (2, 2), (3, 1))
    assert logical_fact_calls == 1

    index.remove(1)
    second = index.packing_decision(epoch=0)
    assert second.view is not None
    assert second.view.per_payload_limits == ((1, 4), (3, 1))
    assert logical_fact_calls == 2
