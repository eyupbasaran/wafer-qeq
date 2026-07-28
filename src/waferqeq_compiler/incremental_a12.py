"""Exact-preserving A1.2 preparation, deadline, and packing slice.

This module is deliberately additive.  It does not replace the sealed A1.1
scheduler and it does not implement a matching policy.  One immutable
``PreparedFixedTreeProblemA12`` is shared by attempts, while each attempt owns
incremental deadline and ready-index state.  Admission is an explicit injected
dependency so the unresolved lexicographic matching remediation cannot be
mistaken for completed work.

The bounded packing view is exact only when the *logical* A1.1 input selects
exact mode.  If A1.1 would enter its fallback, this slice fails closed instead
of applying exact-mode reasoning to a smaller physical view.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass, replace
import hashlib
import json
from math import gcd
from typing import Callable

from .frontier import Link, OperationKey, TreeOperation, build_tree_operations
from .frontier_v2 import (
    BACKWARD_FRONTIER_ALGORITHM,
    DEFAULT_A11_PACKING_LIMITS,
    BackwardFailureTrace,
)
from .ir import (
    MAX_IR_EPOCHS,
    AbstractProfile,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    WorkloadIR,
    abstract_profile_sha256,
    workload_sha256,
)
from .packing import (
    EXACT_MODE,
    PACKING_ALGORITHM,
    PackCandidate,
    PackCandidateSet,
    PackingItem,
    PackingLimits,
    generate_pack_candidates,
)
from .verify import VerificationReport, verify_schedule


A12_INCREMENTAL_SLICE_ALGORITHM = (
    "fixed-tree-backward-incremental-prep-deadline-pack-a1.2-slice-v1"
)
A12_INCREMENTAL_SLICE_SCOPE = (
    "development-only-exact-preparation-deadline-packing-matching-unresolved-injected"
)
A12_BOUNDED_PACKING_ALGORITHM = (
    "persistent-payload-deadline-floor-capacity-view-a1.2-v1"
)
A12_MATCHING_BOUNDARY = (
    "unresolved-exact-equivalent-lexicographic-matching-injected-only"
)


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_nonnegative_int(name: str, value: object) -> None:
    if not _is_int(value) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")


def _resource_inventory(
    profile: AbstractProfile,
    prefix: str,
) -> tuple[tuple[str, int], ...]:
    marker = f"{prefix}:"
    return tuple(
        (name[len(marker) :], capacity)
        for name, capacity in profile.resource_capacities
        if name.startswith(marker) and name[len(marker) :]
    )


def _tree_set_sha256(trees: tuple[MulticastTree, ...]) -> str:
    record = [
        {
            "edges": [list(edge) for edge in tree.edges],
            "root_pe": tree.root_pe,
            "terminal_pes": list(tree.terminal_pes),
            "value_id": tree.value_id,
        }
        for tree in trees
    ]
    encoded = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class ReadyClassMetadataA12:
    """Immutable membership for one ``(link, payload, deadline)`` class."""

    link: Link
    payload_words: int
    deadline: int
    operation_ids: tuple[int, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.link, tuple)
            or len(self.link) != 2
            or not all(_is_int(pe) and pe >= 0 for pe in self.link)
        ):
            raise ValueError("ready-class link is invalid")
        if not _is_int(self.payload_words) or self.payload_words <= 0:
            raise ValueError("ready-class payload must be positive")
        _require_nonnegative_int("ready-class deadline", self.deadline)
        if not self.operation_ids:
            raise ValueError("ready class must contain an operation")
        if self.operation_ids != tuple(sorted(set(self.operation_ids))):
            raise ValueError("ready-class operation IDs are not canonical")


@dataclass(frozen=True, slots=True)
class PreflightFactsA12:
    """Horizon-independent A1.1 preflight facts computed during preparation."""

    oversized_operation_ids: tuple[int, ...]
    resident_words_by_pe: tuple[int, ...]
    memory_overflow_pes: tuple[int, ...]
    sender_inventory: tuple[tuple[str, int], ...]
    receiver_inventory: tuple[tuple[str, int], ...]

    def __post_init__(self) -> None:
        if self.oversized_operation_ids != tuple(
            sorted(set(self.oversized_operation_ids))
        ):
            raise ValueError("oversized operation IDs are not canonical")
        if any(not _is_int(words) or words < 0 for words in self.resident_words_by_pe):
            raise ValueError("resident-word facts are invalid")
        if self.memory_overflow_pes != tuple(sorted(set(self.memory_overflow_pes))):
            raise ValueError("memory-overflow PEs are not canonical")


_PREPARED_DIGEST_FIELDS = (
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


def _prepared_digest_json_value(value: object) -> object:
    if value is None or isinstance(value, (int, str)):
        return value
    if isinstance(value, TreeOperation):
        return {
            "earliest_epoch": value.earliest_epoch,
            "operation_id": value.operation_id,
            "parent_operation_id": value.parent_operation_id,
            "payload_words": value.payload_words,
            "receiver_pe": value.receiver_pe,
            "remaining_tail_epochs": value.remaining_tail_epochs,
            "sender_pe": value.sender_pe,
            "value_id": value.value_id,
        }
    if isinstance(value, ReadyClassMetadataA12):
        return {
            "deadline": value.deadline,
            "link": list(value.link),
            "operation_ids": list(value.operation_ids),
            "payload_words": value.payload_words,
        }
    if isinstance(value, PreflightFactsA12):
        return {
            "memory_overflow_pes": list(value.memory_overflow_pes),
            "oversized_operation_ids": list(value.oversized_operation_ids),
            "receiver_inventory": [list(entry) for entry in value.receiver_inventory],
            "resident_words_by_pe": list(value.resident_words_by_pe),
            "sender_inventory": [list(entry) for entry in value.sender_inventory],
        }
    if isinstance(value, tuple):
        return [_prepared_digest_json_value(entry) for entry in value]
    raise TypeError(f"unsupported prepared digest value type: {type(value).__name__}")


def _prepared_problem_sha256_from_values(values: dict[str, object]) -> str:
    if set(values) != set(_PREPARED_DIGEST_FIELDS):
        raise ValueError("prepared digest fields are incomplete")
    record = {
        "fields": {
            field: _prepared_digest_json_value(values[field])
            for field in _PREPARED_DIGEST_FIELDS
        },
        "schema": "waferqeq.prepared-fixed-tree-a12.v2",
    }
    return hashlib.sha256(
        json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()


@dataclass(frozen=True, slots=True)
class PreparedFixedTreeProblemA12:
    """Immutable fixed-tree problem shared by every A1.2 attempt."""

    workload: WorkloadIR
    trees: tuple[MulticastTree, ...]
    profile: AbstractProfile
    operations: tuple[TreeOperation, ...]
    links: tuple[Link, ...]
    link_offsets: tuple[int, ...]
    operation_ids_by_link: tuple[int, ...]
    link_ordinals_by_operation: tuple[int, ...]
    links_by_operation: tuple[Link, ...]
    payloads_by_operation: tuple[int, ...]
    deadlines_by_operation: tuple[int, ...]
    deadline_ordinals_by_operation: tuple[int, ...]
    parents_by_operation: tuple[int | None, ...]
    values_by_operation: tuple[int, ...]
    keys_by_operation: tuple[OperationKey, ...]
    child_offsets: tuple[int, ...]
    child_ids: tuple[int, ...]
    initial_unscheduled_child_counts: tuple[int, ...]
    initial_leaf_operation_ids: tuple[int, ...]
    deadline_values: tuple[int, ...]
    deadline_initial_counts: tuple[int, ...]
    deadline_operation_ids: tuple[tuple[int, ...], ...]
    ready_classes: tuple[ReadyClassMetadataA12, ...]
    ready_class_offsets_by_link: tuple[int, ...]
    ready_class_ordinals_by_operation: tuple[int, ...]
    preflight: PreflightFactsA12
    workload_sha256: str
    tree_set_sha256: str
    abstract_profile_sha256: str
    prepared_problem_sha256: str
    algorithm: str = A12_INCREMENTAL_SLICE_ALGORITHM
    scope: str = A12_INCREMENTAL_SLICE_SCOPE

    def __post_init__(self) -> None:
        if not isinstance(self.operations, tuple):
            raise TypeError("prepared operations must be a tuple")
        operation_count = len(self.operations)
        parallel_arrays = (
            self.link_ordinals_by_operation,
            self.links_by_operation,
            self.payloads_by_operation,
            self.deadlines_by_operation,
            self.deadline_ordinals_by_operation,
            self.parents_by_operation,
            self.values_by_operation,
            self.keys_by_operation,
            self.initial_unscheduled_child_counts,
            self.ready_class_ordinals_by_operation,
        )
        if any(len(values) != operation_count for values in parallel_arrays):
            raise ValueError("prepared operation arrays have inconsistent lengths")

        expected_links: list[Link] = []
        expected_payloads: list[int] = []
        expected_deadlines: list[int] = []
        expected_parents: list[int | None] = []
        expected_values: list[int] = []
        expected_keys: list[OperationKey] = []
        for operation_id, operation in enumerate(self.operations):
            if not isinstance(operation, TreeOperation):
                raise TypeError(
                    "prepared operations must contain TreeOperation objects"
                )
            if operation.operation_id != operation_id:
                raise ValueError("prepared operation IDs are not contiguous")
            parent = operation.parent_operation_id
            if parent is not None and (
                not _is_int(parent) or not 0 <= parent < operation_count
            ):
                raise ValueError("prepared operation parent is out of range")
            expected_links.append(operation.link)
            expected_payloads.append(operation.payload_words)
            expected_deadlines.append(operation.earliest_epoch)
            expected_parents.append(parent)
            expected_values.append(operation.value_id)
            expected_keys.append(operation.key)
        exact_operation_arrays = (
            ("links", self.links_by_operation, tuple(expected_links)),
            ("payloads", self.payloads_by_operation, tuple(expected_payloads)),
            ("deadlines", self.deadlines_by_operation, tuple(expected_deadlines)),
            ("parents", self.parents_by_operation, tuple(expected_parents)),
            ("values", self.values_by_operation, tuple(expected_values)),
            ("keys", self.keys_by_operation, tuple(expected_keys)),
        )
        for name, observed, expected in exact_operation_arrays:
            if observed != expected:
                raise ValueError(
                    f"prepared {name}_by_operation differs from operations"
                )

        expected_link_domain = tuple(sorted(set(expected_links)))
        if self.links != expected_link_domain:
            raise ValueError("prepared links differ from operations")
        if len(self.link_offsets) != len(self.links) + 1:
            raise ValueError("prepared link offsets have an invalid length")
        if not self.link_offsets or self.link_offsets[0] != 0:
            raise ValueError("prepared link offsets must start at zero")
        if self.link_offsets[-1] != operation_count:
            raise ValueError("prepared link offsets do not cover operations")
        if any(
            first >= second
            for first, second in zip(self.link_offsets, self.link_offsets[1:])
        ):
            raise ValueError("prepared link offsets are not strictly monotone")
        if len(self.operation_ids_by_link) != operation_count:
            raise ValueError("prepared link memberships do not partition operations")
        seen_link_members = [False] * operation_count
        for operation_id in self.operation_ids_by_link:
            if (
                not _is_int(operation_id)
                or not 0 <= operation_id < operation_count
                or seen_link_members[operation_id]
            ):
                raise ValueError(
                    "prepared link memberships do not partition operations"
                )
            seen_link_members[operation_id] = True
        if not all(seen_link_members):
            raise ValueError("prepared link memberships do not partition operations")
        link_ordinal_by_link = {
            link: link_ordinal for link_ordinal, link in enumerate(self.links)
        }
        expected_link_ordinals = tuple(
            link_ordinal_by_link[link] for link in expected_links
        )
        if self.link_ordinals_by_operation != expected_link_ordinals:
            raise ValueError("prepared operation link ordinal is inconsistent")
        for link_ordinal, link in enumerate(self.links):
            members = self.operation_ids_by_link[
                self.link_offsets[link_ordinal] : self.link_offsets[link_ordinal + 1]
            ]
            if any(first >= second for first, second in zip(members, members[1:])):
                raise ValueError("prepared link members are not canonical")
            if any(self.links_by_operation[index] != link for index in members):
                raise ValueError("prepared link member belongs to another link")

        if len(self.child_offsets) != operation_count + 1:
            raise ValueError("prepared CSR offsets have an invalid length")
        if not self.child_offsets or self.child_offsets[0] != 0:
            raise ValueError("prepared CSR offsets must start at zero")
        if self.child_offsets[-1] != len(self.child_ids):
            raise ValueError("prepared CSR offsets do not cover child IDs")
        if any(
            first > second
            for first, second in zip(self.child_offsets, self.child_offsets[1:])
        ):
            raise ValueError("prepared CSR offsets are not monotone")
        csr_parent_by_child: list[int | None] = [None] * operation_count
        for parent in range(operation_count):
            children = self.child_ids[
                self.child_offsets[parent] : self.child_offsets[parent + 1]
            ]
            if any(first >= second for first, second in zip(children, children[1:])):
                raise ValueError("prepared CSR children are not canonical")
            for child in children:
                if not _is_int(child) or not 0 <= child < operation_count:
                    raise ValueError("prepared CSR child ID is out of range")
                if csr_parent_by_child[child] is not None:
                    raise ValueError("prepared CSR repeats a child")
                csr_parent_by_child[child] = parent
        if tuple(csr_parent_by_child) != self.parents_by_operation:
            raise ValueError("prepared CSR disagrees with operation parents")
        expected_child_counts = tuple(
            self.child_offsets[parent + 1] - self.child_offsets[parent]
            for parent in range(operation_count)
        )
        if self.initial_unscheduled_child_counts != expected_child_counts:
            raise ValueError("prepared child counts disagree with CSR")
        if self.initial_leaf_operation_ids != tuple(
            index for index, count in enumerate(expected_child_counts) if count == 0
        ):
            raise ValueError("prepared leaf IDs disagree with child counts")

        expected_deadline_domain = tuple(sorted(set(expected_deadlines)))
        if self.deadline_values != expected_deadline_domain:
            raise ValueError("prepared deadline domain differs from operations")
        if not (
            len(self.deadline_values)
            == len(self.deadline_initial_counts)
            == len(self.deadline_operation_ids)
        ):
            raise ValueError("prepared deadline arrays have inconsistent lengths")
        deadline_ordinal_by_value = {
            deadline: ordinal for ordinal, deadline in enumerate(self.deadline_values)
        }
        expected_deadline_ordinals = tuple(
            deadline_ordinal_by_value[deadline] for deadline in expected_deadlines
        )
        if self.deadline_ordinals_by_operation != expected_deadline_ordinals:
            raise ValueError("prepared operation deadline ordinal is inconsistent")
        seen_deadline_members = [False] * operation_count
        for ordinal, (deadline, count, operation_ids) in enumerate(
            zip(
                self.deadline_values,
                self.deadline_initial_counts,
                self.deadline_operation_ids,
            )
        ):
            if not isinstance(operation_ids, tuple) or not operation_ids:
                raise ValueError("prepared deadline membership is not canonical")
            if any(
                first >= second
                for first, second in zip(operation_ids, operation_ids[1:])
            ):
                raise ValueError("prepared deadline membership is not canonical")
            if count != len(operation_ids):
                raise ValueError("prepared deadline count is inconsistent")
            for operation_id in operation_ids:
                if (
                    not _is_int(operation_id)
                    or not 0 <= operation_id < operation_count
                    or seen_deadline_members[operation_id]
                ):
                    raise ValueError(
                        "prepared deadline memberships do not partition operations"
                    )
                if self.deadlines_by_operation[operation_id] != deadline:
                    raise ValueError("prepared deadline membership is inconsistent")
                if self.deadline_ordinals_by_operation[operation_id] != ordinal:
                    raise ValueError(
                        "prepared deadline membership ordinal is inconsistent"
                    )
                seen_deadline_members[operation_id] = True
        if not all(seen_deadline_members):
            raise ValueError(
                "prepared deadline memberships do not partition operations"
            )

        if len(self.ready_class_offsets_by_link) != len(self.links) + 1:
            raise ValueError("prepared ready-class offsets have an invalid length")
        if (
            not self.ready_class_offsets_by_link
            or self.ready_class_offsets_by_link[0] != 0
            or self.ready_class_offsets_by_link[-1] != len(self.ready_classes)
        ):
            raise ValueError("prepared ready-class offsets do not cover classes")
        if any(
            first >= second
            for first, second in zip(
                self.ready_class_offsets_by_link,
                self.ready_class_offsets_by_link[1:],
            )
        ):
            raise ValueError("prepared ready-class offsets are not strictly monotone")
        class_keys: list[tuple[Link, int, int]] = []
        observed_ready_class_ordinals = [-1] * operation_count
        for ordinal, ready_class in enumerate(self.ready_classes):
            if not isinstance(ready_class, ReadyClassMetadataA12):
                raise TypeError("prepared ready classes must contain metadata objects")
            class_keys.append(
                (
                    ready_class.link,
                    ready_class.payload_words,
                    ready_class.deadline,
                )
            )
            for operation_id in ready_class.operation_ids:
                if not 0 <= operation_id < operation_count:
                    raise ValueError("prepared ready-class operation is out of range")
                if observed_ready_class_ordinals[operation_id] != -1:
                    raise ValueError("prepared ready classes repeat an operation")
                if (
                    self.links_by_operation[operation_id] != ready_class.link
                    or self.payloads_by_operation[operation_id]
                    != ready_class.payload_words
                    or self.deadlines_by_operation[operation_id] != ready_class.deadline
                ):
                    raise ValueError(
                        "prepared ready class differs from operation facts"
                    )
                observed_ready_class_ordinals[operation_id] = ordinal
        expected_class_keys = tuple(
            sorted(
                set(
                    zip(
                        self.links_by_operation,
                        self.payloads_by_operation,
                        self.deadlines_by_operation,
                    )
                )
            )
        )
        if tuple(class_keys) != expected_class_keys:
            raise ValueError("prepared ready-class domain is not canonical")
        if tuple(observed_ready_class_ordinals) != (
            self.ready_class_ordinals_by_operation
        ):
            raise ValueError("prepared operation ready-class ordinal is inconsistent")
        for link_ordinal, link in enumerate(self.links):
            classes = self.ready_classes[
                self.ready_class_offsets_by_link[
                    link_ordinal
                ] : self.ready_class_offsets_by_link[link_ordinal + 1]
            ]
            if any(entry.link != link for entry in classes):
                raise ValueError("prepared ready class belongs to another link")

        expected_resident_words = [0] * self.workload.mesh.pe_count
        for tree in self.trees:
            nodes = {tree.root_pe}
            for sender, receiver in tree.edges:
                nodes.add(sender)
                nodes.add(receiver)
            payload = self.workload.demands[tree.value_id].payload_words
            for pe in nodes:
                expected_resident_words[pe] += payload
        expected_preflight = PreflightFactsA12(
            oversized_operation_ids=tuple(
                operation.operation_id
                for operation in self.operations
                if operation.payload_words > self.profile.max_batch_words
            ),
            resident_words_by_pe=tuple(expected_resident_words),
            memory_overflow_pes=tuple(
                pe
                for pe, words in enumerate(expected_resident_words)
                if words > self.profile.max_resident_words_per_pe
            ),
            sender_inventory=_resource_inventory(self.profile, "sender"),
            receiver_inventory=_resource_inventory(self.profile, "receiver"),
        )
        if self.preflight != expected_preflight:
            raise ValueError("prepared preflight facts are inconsistent")

        if self.algorithm != A12_INCREMENTAL_SLICE_ALGORITHM:
            raise ValueError("prepared A1.2 algorithm identity changed")
        if self.scope != A12_INCREMENTAL_SLICE_SCOPE:
            raise ValueError("prepared A1.2 scope changed")
        for digest in (
            self.workload_sha256,
            self.tree_set_sha256,
            self.abstract_profile_sha256,
            self.prepared_problem_sha256,
        ):
            if len(digest) != 64 or any(
                character not in "0123456789abcdef" for character in digest
            ):
                raise ValueError("prepared digest is not lowercase SHA-256")
        if self.workload_sha256 != workload_sha256(self.workload):
            raise ValueError("prepared workload digest is inconsistent")
        if self.tree_set_sha256 != _tree_set_sha256(self.trees):
            raise ValueError("prepared tree-set digest is inconsistent")
        if self.abstract_profile_sha256 != abstract_profile_sha256(self.profile):
            raise ValueError("prepared abstract-profile digest is inconsistent")
        digest_values = {
            field: getattr(self, field) for field in _PREPARED_DIGEST_FIELDS
        }
        expected_prepared_digest = _prepared_problem_sha256_from_values(digest_values)
        if self.prepared_problem_sha256 != expected_prepared_digest:
            raise ValueError("prepared problem digest does not bind its facts")


def prepare_fixed_tree_problem_a12(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
) -> PreparedFixedTreeProblemA12:
    """Build and bind the immutable fixed-tree problem exactly once per compile."""

    if not isinstance(workload, WorkloadIR):
        raise TypeError("workload must be WorkloadIR")
    if not isinstance(trees, tuple) or not all(
        isinstance(tree, MulticastTree) for tree in trees
    ):
        raise TypeError("trees must be a tuple of MulticastTree objects")
    if not isinstance(profile, AbstractProfile):
        raise TypeError("profile must be AbstractProfile")

    operations = build_tree_operations(workload, trees)
    operation_count = len(operations)
    if tuple(operation.operation_id for operation in operations) != tuple(
        range(operation_count)
    ):
        raise AssertionError("tree operation IDs are not contiguous")

    children: list[list[int]] = [[] for _ in operations]
    for operation in operations:
        parent = operation.parent_operation_id
        if parent is not None:
            children[parent].append(operation.operation_id)
    for entries in children:
        entries.sort()
    child_offsets = [0]
    child_ids: list[int] = []
    for entries in children:
        child_ids.extend(entries)
        child_offsets.append(len(child_ids))
    child_counts = tuple(len(entries) for entries in children)

    links = tuple(sorted({operation.link for operation in operations}))
    link_ordinal_by_link = {
        link: link_ordinal for link_ordinal, link in enumerate(links)
    }
    operation_ids_by_link_lists: list[list[int]] = [[] for _ in links]
    link_ordinals_by_operation: list[int] = []
    for operation in operations:
        try:
            link_ordinal = link_ordinal_by_link[operation.link]
        except KeyError as error:
            raise AssertionError("prepared operation link is absent") from error
        link_ordinals_by_operation.append(link_ordinal)
        operation_ids_by_link_lists[link_ordinal].append(operation.operation_id)
    link_offsets = [0]
    operation_ids_by_link: list[int] = []
    for members in operation_ids_by_link_lists:
        operation_ids_by_link.extend(members)
        link_offsets.append(len(operation_ids_by_link))

    deadline_members: dict[int, list[int]] = defaultdict(list)
    ready_members: dict[tuple[Link, int, int], list[int]] = defaultdict(list)
    for operation in operations:
        deadline_members[operation.earliest_epoch].append(operation.operation_id)
        ready_members[
            (operation.link, operation.payload_words, operation.earliest_epoch)
        ].append(operation.operation_id)
    deadline_values = tuple(sorted(deadline_members))
    deadline_operation_ids = tuple(
        tuple(sorted(deadline_members[deadline])) for deadline in deadline_values
    )
    ready_classes = tuple(
        ReadyClassMetadataA12(
            link=link,
            payload_words=payload,
            deadline=deadline,
            operation_ids=tuple(sorted(operation_ids)),
        )
        for (link, payload, deadline), operation_ids in sorted(ready_members.items())
    )
    deadline_ordinal_by_value = {
        deadline: deadline_ordinal
        for deadline_ordinal, deadline in enumerate(deadline_values)
    }
    deadline_ordinals_by_operation = tuple(
        deadline_ordinal_by_value[operation.earliest_epoch] for operation in operations
    )
    ready_class_counts_by_link = [0] * len(links)
    ready_class_ordinals_by_operation = [-1] * operation_count
    for ready_class_ordinal, entry in enumerate(ready_classes):
        try:
            link_ordinal = link_ordinal_by_link[entry.link]
        except KeyError as error:
            raise AssertionError("prepared ready-class link is absent") from error
        ready_class_counts_by_link[link_ordinal] += 1
        for operation_id in entry.operation_ids:
            if ready_class_ordinals_by_operation[operation_id] != -1:
                raise AssertionError("operation repeats across ready classes")
            ready_class_ordinals_by_operation[operation_id] = ready_class_ordinal
    if any(ordinal < 0 for ordinal in ready_class_ordinals_by_operation):
        raise AssertionError("ready classes omit an operation")
    ready_class_offsets_by_link = [0]
    for count in ready_class_counts_by_link:
        ready_class_offsets_by_link.append(ready_class_offsets_by_link[-1] + count)

    resident_words = [0] * workload.mesh.pe_count
    for tree in trees:
        nodes = {tree.root_pe}
        for sender, receiver in tree.edges:
            nodes.add(sender)
            nodes.add(receiver)
        payload = workload.demands[tree.value_id].payload_words
        for pe in nodes:
            resident_words[pe] += payload
    preflight = PreflightFactsA12(
        oversized_operation_ids=tuple(
            operation.operation_id
            for operation in operations
            if operation.payload_words > profile.max_batch_words
        ),
        resident_words_by_pe=tuple(resident_words),
        memory_overflow_pes=tuple(
            pe
            for pe, words in enumerate(resident_words)
            if words > profile.max_resident_words_per_pe
        ),
        sender_inventory=_resource_inventory(profile, "sender"),
        receiver_inventory=_resource_inventory(profile, "receiver"),
    )

    workload_digest = workload_sha256(workload)
    tree_digest = _tree_set_sha256(trees)
    profile_digest = abstract_profile_sha256(profile)
    link_offsets_tuple = tuple(link_offsets)
    operation_ids_by_link_tuple = tuple(operation_ids_by_link)
    link_ordinals_tuple = tuple(link_ordinals_by_operation)
    links_by_operation = tuple(operation.link for operation in operations)
    payloads_by_operation = tuple(operation.payload_words for operation in operations)
    deadlines_by_operation = tuple(operation.earliest_epoch for operation in operations)
    parents_by_operation = tuple(
        operation.parent_operation_id for operation in operations
    )
    values_by_operation = tuple(operation.value_id for operation in operations)
    keys_by_operation = tuple(operation.key for operation in operations)
    child_offsets_tuple = tuple(child_offsets)
    child_ids_tuple = tuple(child_ids)
    initial_leaf_operation_ids = tuple(
        index for index, count in enumerate(child_counts) if count == 0
    )
    deadline_initial_counts = tuple(
        len(operation_ids) for operation_ids in deadline_operation_ids
    )
    ready_class_offsets_tuple = tuple(ready_class_offsets_by_link)
    ready_class_ordinals_tuple = tuple(ready_class_ordinals_by_operation)
    preparation_values: dict[str, object] = {
        "operations": operations,
        "links": links,
        "link_offsets": link_offsets_tuple,
        "operation_ids_by_link": operation_ids_by_link_tuple,
        "link_ordinals_by_operation": link_ordinals_tuple,
        "links_by_operation": links_by_operation,
        "payloads_by_operation": payloads_by_operation,
        "deadlines_by_operation": deadlines_by_operation,
        "deadline_ordinals_by_operation": deadline_ordinals_by_operation,
        "parents_by_operation": parents_by_operation,
        "values_by_operation": values_by_operation,
        "keys_by_operation": keys_by_operation,
        "child_offsets": child_offsets_tuple,
        "child_ids": child_ids_tuple,
        "initial_unscheduled_child_counts": child_counts,
        "initial_leaf_operation_ids": initial_leaf_operation_ids,
        "deadline_values": deadline_values,
        "deadline_initial_counts": deadline_initial_counts,
        "deadline_operation_ids": deadline_operation_ids,
        "ready_classes": ready_classes,
        "ready_class_offsets_by_link": ready_class_offsets_tuple,
        "ready_class_ordinals_by_operation": ready_class_ordinals_tuple,
        "preflight": preflight,
        "workload_sha256": workload_digest,
        "tree_set_sha256": tree_digest,
        "abstract_profile_sha256": profile_digest,
        "algorithm": A12_INCREMENTAL_SLICE_ALGORITHM,
        "scope": A12_INCREMENTAL_SLICE_SCOPE,
    }
    preparation_digest = _prepared_problem_sha256_from_values(preparation_values)

    return PreparedFixedTreeProblemA12(
        workload=workload,
        trees=trees,
        profile=profile,
        operations=operations,
        links=links,
        link_offsets=link_offsets_tuple,
        operation_ids_by_link=operation_ids_by_link_tuple,
        link_ordinals_by_operation=link_ordinals_tuple,
        links_by_operation=links_by_operation,
        payloads_by_operation=payloads_by_operation,
        deadlines_by_operation=deadlines_by_operation,
        deadline_ordinals_by_operation=deadline_ordinals_by_operation,
        parents_by_operation=parents_by_operation,
        values_by_operation=values_by_operation,
        keys_by_operation=keys_by_operation,
        child_offsets=child_offsets_tuple,
        child_ids=child_ids_tuple,
        initial_unscheduled_child_counts=child_counts,
        initial_leaf_operation_ids=initial_leaf_operation_ids,
        deadline_values=deadline_values,
        deadline_initial_counts=deadline_initial_counts,
        deadline_operation_ids=deadline_operation_ids,
        ready_classes=ready_classes,
        ready_class_offsets_by_link=ready_class_offsets_tuple,
        ready_class_ordinals_by_operation=ready_class_ordinals_tuple,
        preflight=preflight,
        workload_sha256=workload_digest,
        tree_set_sha256=tree_digest,
        abstract_profile_sha256=profile_digest,
        prepared_problem_sha256=preparation_digest,
    )


class DeadlineBucketsA12:
    """Mutable live-deadline counts with one monotonically decreasing maximum."""

    __slots__ = (
        "_counts",
        "_live",
        "_live_count",
        "_max_index",
        "_pointer_step_count",
        "_prepared",
    )

    def __init__(self, prepared: PreparedFixedTreeProblemA12) -> None:
        if not isinstance(prepared, PreparedFixedTreeProblemA12):
            raise TypeError("prepared must be PreparedFixedTreeProblemA12")
        self._prepared = prepared
        self._counts = list(prepared.deadline_initial_counts)
        self._live = [True] * len(prepared.operations)
        self._live_count = len(prepared.operations)
        self._max_index = len(self._counts) - 1
        self._pointer_step_count = 0
        self._retreat_maximum()

    @property
    def live_count(self) -> int:
        return self._live_count

    @property
    def greatest_live_deadline(self) -> int | None:
        if self._max_index < 0:
            return None
        return self._prepared.deadline_values[self._max_index]

    @property
    def maximum_pointer_step_count(self) -> int:
        return self._pointer_step_count

    def is_live(self, operation_id: int) -> bool:
        _require_nonnegative_int("operation_id", operation_id)
        if operation_id >= len(self._live):
            raise IndexError("operation_id is outside the prepared problem")
        return self._live[operation_id]

    def remove(self, operation_id: int) -> None:
        if not self.is_live(operation_id):
            raise ValueError("deadline operation is already removed")
        deadline = self._prepared.deadlines_by_operation[operation_id]
        deadline_index = self._prepared.deadline_ordinals_by_operation[operation_id]
        if self._prepared.deadline_values[deadline_index] != deadline:
            raise AssertionError("prepared operation deadline is absent")
        self._live[operation_id] = False
        self._live_count -= 1
        self._counts[deadline_index] -= 1
        if self._counts[deadline_index] < 0:
            raise AssertionError("deadline bucket count became negative")
        if deadline_index == self._max_index and self._counts[deadline_index] == 0:
            self._retreat_maximum()

    def live_operation_ids_at_or_after(
        self,
        deadline: int,
    ) -> tuple[int, ...]:
        _require_nonnegative_int("deadline", deadline)
        start = bisect_left(self._prepared.deadline_values, deadline)
        return tuple(
            sorted(
                operation_id
                for operation_ids in self._prepared.deadline_operation_ids[start:]
                for operation_id in operation_ids
                if self._live[operation_id]
            )
        )

    def live_operation_ids_after(self, deadline: int) -> tuple[int, ...]:
        _require_nonnegative_int("deadline", deadline)
        start = bisect_right(self._prepared.deadline_values, deadline)
        return tuple(
            sorted(
                operation_id
                for operation_ids in self._prepared.deadline_operation_ids[start:]
                for operation_id in operation_ids
                if self._live[operation_id]
            )
        )

    def all_live_operation_ids(self) -> tuple[int, ...]:
        return tuple(
            operation_id for operation_id, live in enumerate(self._live) if live
        )

    def _retreat_maximum(self) -> None:
        while self._max_index >= 0 and self._counts[self._max_index] == 0:
            self._max_index -= 1
            self._pointer_step_count += 1


class _Fenwick:
    __slots__ = ("_size", "_tree")

    def __init__(self, size: int) -> None:
        _require_nonnegative_int("Fenwick size", size)
        self._size = size
        self._tree = [0] * (size + 1)

    @property
    def total(self) -> int:
        return self.prefix_sum(self._size)

    def add(self, index: int, delta: int) -> None:
        if not 0 <= index < self._size:
            raise IndexError("Fenwick index is out of range")
        if not _is_int(delta):
            raise TypeError("Fenwick delta must be an integer")
        cursor = index + 1
        while cursor <= self._size:
            self._tree[cursor] += delta
            cursor += cursor & -cursor

    def prefix_sum(self, end: int) -> int:
        if not 0 <= end <= self._size:
            raise IndexError("Fenwick prefix endpoint is out of range")
        result = 0
        cursor = end
        while cursor:
            result += self._tree[cursor]
            cursor -= cursor & -cursor
        return result

    def select(self, rank: int) -> int:
        """Return the zero-based index of a one-based positive prefix rank."""

        if not _is_int(rank) or not 1 <= rank <= self.total:
            raise ValueError("Fenwick rank is outside the live population")
        index = 0
        bit = 1 << (self._size.bit_length() - 1) if self._size else 0
        remaining = rank
        while bit:
            candidate = index + bit
            if candidate <= self._size and self._tree[candidate] < remaining:
                remaining -= self._tree[candidate]
                index = candidate
            bit >>= 1
        return index


class _GcdSegmentTree:
    """Point-updated GCD aggregate over a fixed canonical payload domain."""

    __slots__ = ("_base", "_size", "_tree")

    def __init__(self, size: int) -> None:
        _require_nonnegative_int("GCD segment-tree size", size)
        base = 1
        while base < size:
            base <<= 1
        self._base = base
        self._size = size
        self._tree = [0] * (2 * base)

    @property
    def aggregate(self) -> int:
        return self._tree[1]

    def set(self, index: int, value: int) -> None:
        if not 0 <= index < self._size:
            raise IndexError("GCD segment-tree index is out of range")
        _require_nonnegative_int("GCD segment-tree value", value)
        cursor = self._base + index
        self._tree[cursor] = value
        cursor >>= 1
        while cursor:
            updated = gcd(self._tree[cursor << 1], self._tree[(cursor << 1) | 1])
            if self._tree[cursor] == updated:
                break
            self._tree[cursor] = updated
            cursor >>= 1


class ActiveLinkIndexA12:
    """Deterministic ordered active subset over immutable link ordinals.

    This development-only substrate uses the same static canonical link domain
    for an entire attempt.  A Fenwick population index enumerates only active
    ordinals; slot construction never scans every prepared link.
    """

    __slots__ = ("_active", "_fenwick", "_links")

    def __init__(self, links: tuple[Link, ...]) -> None:
        if not isinstance(links, tuple):
            raise TypeError("links must be a tuple")
        if links != tuple(sorted(set(links))):
            raise ValueError("active-link domain is not canonical")
        self._links = links
        self._active = [False] * len(links)
        self._fenwick = _Fenwick(len(links))

    @property
    def links(self) -> tuple[Link, ...]:
        return self._links

    @property
    def active_count(self) -> int:
        return self._fenwick.total

    def _require_ordinal(self, link_ordinal: int) -> None:
        _require_nonnegative_int("active link ordinal", link_ordinal)
        if link_ordinal >= len(self._links):
            raise IndexError("active link ordinal is out of range")

    def is_active_ordinal(self, link_ordinal: int) -> bool:
        self._require_ordinal(link_ordinal)
        return self._active[link_ordinal]

    def activate_ordinal(self, link_ordinal: int) -> None:
        self._require_ordinal(link_ordinal)
        if self._active[link_ordinal]:
            raise ValueError("link is already active")
        self._active[link_ordinal] = True
        self._fenwick.add(link_ordinal, 1)

    def deactivate_ordinal(self, link_ordinal: int) -> None:
        self._require_ordinal(link_ordinal)
        if not self._active[link_ordinal]:
            raise ValueError("link is not active")
        self._active[link_ordinal] = False
        self._fenwick.add(link_ordinal, -1)

    def active_ordinals(self) -> tuple[int, ...]:
        return tuple(
            self._fenwick.select(rank) for rank in range(1, self.active_count + 1)
        )

    def active_links(self) -> tuple[Link, ...]:
        return tuple(self._links[ordinal] for ordinal in self.active_ordinals())

    def assert_empty(self) -> None:
        if self.active_count or any(self._active):
            raise AssertionError("active-link index retained live entries")


class _ReadyBucket:
    __slots__ = ("_fenwick", "_live", "_operation_ids", "_position")

    def __init__(self, operation_ids: tuple[int, ...]) -> None:
        if not operation_ids:
            raise ValueError("ready bucket must have immutable members")
        self._operation_ids = operation_ids
        self._position = {
            operation_id: index for index, operation_id in enumerate(operation_ids)
        }
        self._live = [False] * len(operation_ids)
        self._fenwick = _Fenwick(len(operation_ids))

    @property
    def count(self) -> int:
        return self._fenwick.total

    def insert(self, operation_id: int) -> None:
        try:
            index = self._position[operation_id]
        except KeyError as error:
            raise ValueError("operation is outside the ready bucket") from error
        if self._live[index]:
            raise ValueError("operation is already ready")
        self._live[index] = True
        self._fenwick.add(index, 1)

    def remove(self, operation_id: int) -> None:
        try:
            index = self._position[operation_id]
        except KeyError as error:
            raise ValueError("operation is outside the ready bucket") from error
        if not self._live[index]:
            raise ValueError("operation is not ready")
        self._live[index] = False
        self._fenwick.add(index, -1)

    def first(self, limit: int) -> tuple[int, ...]:
        _require_nonnegative_int("ready-bucket limit", limit)
        count = min(limit, self.count)
        return tuple(
            self._operation_ids[self._fenwick.select(rank)]
            for rank in range(1, count + 1)
        )


class _PayloadDeadlineIndex:
    __slots__ = (
        "_buckets",
        "_count",
        "_deadline_fenwick",
        "_deadlines",
        "_deadlines_by_operation",
    )

    def __init__(
        self,
        classes: tuple[ReadyClassMetadataA12, ...],
        *,
        deadlines_by_operation: tuple[int, ...],
    ) -> None:
        if not classes:
            raise ValueError("payload deadline index needs immutable classes")
        if not isinstance(deadlines_by_operation, tuple):
            raise TypeError("deadlines_by_operation must be a tuple")
        self._deadlines = tuple(entry.deadline for entry in classes)
        if self._deadlines != tuple(sorted(set(self._deadlines))):
            raise ValueError("payload deadline classes are not canonical")
        self._buckets = tuple(_ReadyBucket(entry.operation_ids) for entry in classes)
        self._deadlines_by_operation = deadlines_by_operation
        self._deadline_fenwick = _Fenwick(len(classes))
        self._count = 0

    @property
    def count(self) -> int:
        return self._count

    def _bucket_position(self, operation_id: int) -> int:
        _require_nonnegative_int("ready operation_id", operation_id)
        if operation_id >= len(self._deadlines_by_operation):
            raise ValueError("operation is outside the payload deadline index")
        deadline = self._deadlines_by_operation[operation_id]
        position = bisect_left(self._deadlines, deadline)
        if position >= len(self._deadlines) or self._deadlines[position] != deadline:
            raise ValueError("operation is outside the payload deadline index")
        return position

    def insert(self, operation_id: int) -> None:
        position = self._bucket_position(operation_id)
        bucket = self._buckets[position]
        was_empty = bucket.count == 0
        bucket.insert(operation_id)
        self._count += 1
        if was_empty:
            self._deadline_fenwick.add(position, 1)

    def remove(self, operation_id: int) -> None:
        position = self._bucket_position(operation_id)
        bucket = self._buckets[position]
        bucket.remove(operation_id)
        self._count -= 1
        if self._count < 0:
            raise AssertionError("payload deadline count became negative")
        if bucket.count == 0:
            self._deadline_fenwick.add(position, -1)

    def first_for_epoch(self, epoch: int, limit: int) -> tuple[int, ...]:
        """Return the exact A1.1 dominance prefix without scanning all members.

        The caller has already passed the global expired-deadline check, so
        every ready deadline is at most ``epoch``.  Consequently the due
        bucket is the maximum possible deadline bucket, and due-first followed
        by descending lower deadlines is exactly A1.1's
        ``(-is_due, -deadline, key, id)`` order.  Each bucket's Fenwick rank
        selection supplies canonical key/ID order.
        """

        _require_nonnegative_int("epoch", epoch)
        _require_nonnegative_int("bounded payload limit", limit)
        if limit == 0:
            return ()
        above = self._deadline_fenwick.total - self._deadline_fenwick.prefix_sum(
            bisect_right(self._deadlines, epoch)
        )
        if above:
            raise ValueError("ready index contains an expired deadline")

        result: list[int] = []
        due_position = bisect_left(self._deadlines, epoch)
        if (
            due_position < len(self._deadlines)
            and self._deadlines[due_position] == epoch
        ):
            result.extend(self._buckets[due_position].first(limit))
        remaining = limit - len(result)
        lower_nonempty_count = self._deadline_fenwick.prefix_sum(
            bisect_left(self._deadlines, epoch)
        )
        while remaining and lower_nonempty_count:
            position = self._deadline_fenwick.select(lower_nonempty_count)
            selected = self._buckets[position].first(remaining)
            result.extend(selected)
            remaining -= len(selected)
            lower_nonempty_count -= 1
        return tuple(result)


@dataclass(frozen=True, slots=True)
class LogicalPackingFactsA12:
    """Full logical A1.1 limit-routing quantities for one ready link."""

    item_count: int
    total_payload_words: int
    payload_gcd_words: int
    scaled_capacity_words: int
    scaled_total_payload_words: int
    exact_transition_upper_bound: int
    fallback_reason: str | None

    def __post_init__(self) -> None:
        for name, value in (
            ("item_count", self.item_count),
            ("total_payload_words", self.total_payload_words),
            ("payload_gcd_words", self.payload_gcd_words),
            ("scaled_capacity_words", self.scaled_capacity_words),
            ("scaled_total_payload_words", self.scaled_total_payload_words),
            (
                "exact_transition_upper_bound",
                self.exact_transition_upper_bound,
            ),
        ):
            _require_nonnegative_int(name, value)
        if self.item_count and self.payload_gcd_words == 0:
            raise ValueError("nonempty logical packing facts have zero GCD")


@dataclass(frozen=True, slots=True)
class BoundedPackingViewA12:
    """At most ``sum_w floor(C/w)`` exact-dominance representatives."""

    epoch: int
    capacity_words: int
    items: tuple[PackingItem, ...]
    per_payload_limits: tuple[tuple[int, int], ...]
    logical_facts: LogicalPackingFactsA12
    bound_item_count: int
    algorithm: str = A12_BOUNDED_PACKING_ALGORITHM

    def __post_init__(self) -> None:
        _require_nonnegative_int("bounded-view epoch", self.epoch)
        if not _is_int(self.capacity_words) or self.capacity_words <= 0:
            raise ValueError("bounded-view capacity must be positive")
        if self.items != tuple(sorted(self.items, key=lambda item: item.canonical_key)):
            raise ValueError("bounded packing items are not canonical")
        if len(self.items) > self.bound_item_count:
            raise ValueError("bounded packing view exceeds floor-capacity bound")
        if self.algorithm != A12_BOUNDED_PACKING_ALGORITHM:
            raise ValueError("bounded packing algorithm identity changed")


@dataclass(frozen=True, slots=True)
class PackingDecisionA12:
    """An exact bounded decision or an explicit unsupported A1.1 fallback."""

    status: str
    view: BoundedPackingViewA12 | None
    candidates: PackCandidateSet | None
    fallback_reason: str | None
    legacy_mode_preserved: bool

    def __post_init__(self) -> None:
        if self.status == "exact":
            if self.view is None or self.candidates is None:
                raise ValueError("exact A1.2 packing decision is incomplete")
            if self.candidates.mode != EXACT_MODE:
                raise ValueError("exact A1.2 packing decision is not exact")
            if self.fallback_reason is not None:
                raise ValueError("exact A1.2 packing decision has a fallback")
        elif self.status == "unsupported-a11-fallback":
            if self.view is not None or self.candidates is not None:
                raise ValueError("unsupported fallback exposes a bounded result")
            if self.fallback_reason is None:
                raise ValueError("unsupported fallback lacks its A1.1 reason")
        else:
            raise ValueError("unsupported A1.2 packing decision status")
        if not self.legacy_mode_preserved:
            raise ValueError("A1.2 packing silently changed A1.1 mode routing")


class LinkReadyIndexA12:
    """Persistent deterministic ready membership for one directed link.

    The scheduler constructs this object with one prepartitioned member span
    and one prepartitioned ready-class span from the shared prepared problem.
    Direct test construction remains available, but only that convenience path
    scans the supplied operation tuple to discover members.
    """

    __slots__ = (
        "_active_payload_fenwick",
        "_bound_item_count",
        "_capacity_words",
        "_classes",
        "_deadlines_by_operation",
        "_generation",
        "_link",
        "_logical_count",
        "_member_operation_ids",
        "_operations",
        "_payload_counts",
        "_payload_gcd_tree",
        "_payload_indexes",
        "_payload_ordinal_by_value",
        "_payload_values",
        "_total_payload_words",
    )

    def __init__(
        self,
        operations: tuple[TreeOperation, ...],
        *,
        link: Link,
        capacity_words: int,
        class_metadata: tuple[ReadyClassMetadataA12, ...] | None = None,
        member_operation_ids: tuple[int, ...] | None = None,
        deadlines_by_operation: tuple[int, ...] | None = None,
    ) -> None:
        if not isinstance(operations, tuple):
            raise TypeError("operations must be a tuple")
        if not _is_int(capacity_words) or capacity_words <= 0:
            raise ValueError("capacity_words must be a positive integer")
        if (
            not isinstance(link, tuple)
            or len(link) != 2
            or not all(_is_int(pe) and pe >= 0 for pe in link)
        ):
            raise ValueError("link is invalid")

        if member_operation_ids is None:
            if not all(
                isinstance(operation, TreeOperation) for operation in operations
            ):
                raise TypeError("operations must be a tuple of TreeOperation objects")
            if tuple(operation.operation_id for operation in operations) != tuple(
                range(len(operations))
            ):
                raise ValueError("operation IDs must be contiguous")
            active_member_ids = tuple(
                operation.operation_id
                for operation in operations
                if operation.link == link
            )
        else:
            if not isinstance(
                member_operation_ids, tuple
            ) or member_operation_ids != tuple(sorted(set(member_operation_ids))):
                raise ValueError("link member operation IDs are not canonical")
            active_member_ids = member_operation_ids
            for operation_id in active_member_ids:
                _require_nonnegative_int(
                    "link member operation_id",
                    operation_id,
                )
                if operation_id >= len(operations):
                    raise ValueError("link member operation is out of range")
                operation = operations[operation_id]
                if (
                    not isinstance(operation, TreeOperation)
                    or operation.operation_id != operation_id
                ):
                    raise ValueError("link member operation is not directly indexed")
                if operation.link != link:
                    raise ValueError("link member operation belongs to another link")
        if not active_member_ids:
            raise ValueError("link index must contain an operation")
        if any(
            operations[operation_id].payload_words > capacity_words
            for operation_id in active_member_ids
        ):
            raise ValueError("link index operation exceeds batch capacity")

        if deadlines_by_operation is None:
            active_deadlines = tuple(
                operation.earliest_epoch for operation in operations
            )
        else:
            if not isinstance(deadlines_by_operation, tuple) or len(
                deadlines_by_operation
            ) != len(operations):
                raise ValueError("deadlines_by_operation does not cover operations")
            active_deadlines = deadlines_by_operation
        if any(
            active_deadlines[operation_id] != operations[operation_id].earliest_epoch
            for operation_id in active_member_ids
        ):
            raise ValueError("shared operation deadline differs from operation facts")

        if class_metadata is None:
            members: dict[tuple[int, int], list[int]] = defaultdict(list)
            for operation_id in active_member_ids:
                operation = operations[operation_id]
                members[(operation.payload_words, operation.earliest_epoch)].append(
                    operation_id
                )
            active_classes = tuple(
                ReadyClassMetadataA12(
                    link=link,
                    payload_words=payload,
                    deadline=deadline,
                    operation_ids=tuple(
                        sorted(
                            operation_ids,
                            key=lambda operation_id: (
                                operations[operation_id].key,
                                operation_id,
                            ),
                        )
                    ),
                )
                for (payload, deadline), operation_ids in sorted(members.items())
            )
        else:
            if not isinstance(class_metadata, tuple):
                raise TypeError("class_metadata must be a tuple")
            active_classes = class_metadata
            if any(entry.link != link for entry in active_classes):
                raise ValueError("ready-class metadata contains another link")
        expected_members = set(active_member_ids)
        observed_members: set[int] = set()
        for entry in active_classes:
            for operation_id in entry.operation_ids:
                if (
                    operation_id not in expected_members
                    or operation_id in observed_members
                ):
                    raise ValueError("ready-class metadata does not cover the link")
                observed_members.add(operation_id)
        if observed_members != expected_members:
            raise ValueError("ready-class metadata does not cover the link")
        for entry in active_classes:
            if any(
                (
                    operations[operation_id].payload_words != entry.payload_words
                    or active_deadlines[operation_id] != entry.deadline
                )
                for operation_id in entry.operation_ids
            ):
                raise ValueError("ready-class metadata differs from operations")
        by_payload: dict[int, list[ReadyClassMetadataA12]] = defaultdict(list)
        for entry in active_classes:
            by_payload[entry.payload_words].append(entry)
        self._payload_indexes = {
            payload: _PayloadDeadlineIndex(
                tuple(entries),
                deadlines_by_operation=active_deadlines,
            )
            for payload, entries in sorted(by_payload.items())
        }
        self._payload_values = tuple(self._payload_indexes)
        self._payload_ordinal_by_value = {
            payload: ordinal for ordinal, payload in enumerate(self._payload_values)
        }
        self._payload_counts = {payload: 0 for payload in self._payload_values}
        self._active_payload_fenwick = _Fenwick(len(self._payload_values))
        self._payload_gcd_tree = _GcdSegmentTree(len(self._payload_values))
        self._bound_item_count = sum(
            capacity_words // payload for payload in self._payload_values
        )
        self._classes = active_classes
        self._capacity_words = capacity_words
        self._deadlines_by_operation = active_deadlines
        self._link = link
        self._member_operation_ids = active_member_ids
        self._operations = operations
        self._generation = 0
        self._logical_count = 0
        self._total_payload_words = 0

    @classmethod
    def from_prepared(
        cls,
        prepared: PreparedFixedTreeProblemA12,
        *,
        link_ordinal: int,
    ) -> LinkReadyIndexA12:
        """Construct from one prepared member/class span in total linear work."""

        if not isinstance(prepared, PreparedFixedTreeProblemA12):
            raise TypeError("prepared must be PreparedFixedTreeProblemA12")
        _require_nonnegative_int("link_ordinal", link_ordinal)
        if link_ordinal >= len(prepared.links):
            raise IndexError("link_ordinal is outside the prepared problem")
        member_start = prepared.link_offsets[link_ordinal]
        member_end = prepared.link_offsets[link_ordinal + 1]
        class_start = prepared.ready_class_offsets_by_link[link_ordinal]
        class_end = prepared.ready_class_offsets_by_link[link_ordinal + 1]
        return cls(
            prepared.operations,
            link=prepared.links[link_ordinal],
            capacity_words=prepared.profile.max_batch_words,
            class_metadata=prepared.ready_classes[class_start:class_end],
            member_operation_ids=prepared.operation_ids_by_link[
                member_start:member_end
            ],
            deadlines_by_operation=prepared.deadlines_by_operation,
        )

    def _operation(self, operation_id: int) -> TreeOperation:
        _require_nonnegative_int("ready operation_id", operation_id)
        if operation_id >= len(self._operations):
            raise ValueError("operation does not belong to this link")
        operation = self._operations[operation_id]
        if (
            not isinstance(operation, TreeOperation)
            or operation.operation_id != operation_id
            or operation.link != self._link
        ):
            raise ValueError("operation does not belong to this link")
        return operation

    @property
    def link(self) -> Link:
        return self._link

    @property
    def member_operation_ids(self) -> tuple[int, ...]:
        return self._member_operation_ids

    @property
    def generation(self) -> int:
        return self._generation

    @property
    def ready_count(self) -> int:
        return self._logical_count

    @property
    def total_payload_words(self) -> int:
        return self._total_payload_words

    @property
    def active_payload_count(self) -> int:
        return self._active_payload_fenwick.total

    def _active_payload_ordinals(self) -> tuple[int, ...]:
        return tuple(
            self._active_payload_fenwick.select(rank)
            for rank in range(1, self.active_payload_count + 1)
        )

    @property
    def payload_histogram(self) -> tuple[tuple[int, int], ...]:
        return tuple(
            (
                self._payload_values[ordinal],
                self._payload_counts[self._payload_values[ordinal]],
            )
            for ordinal in self._active_payload_ordinals()
        )

    def insert(self, operation_id: int) -> None:
        operation = self._operation(operation_id)
        payload = operation.payload_words
        try:
            payload_index = self._payload_indexes[payload]
            payload_ordinal = self._payload_ordinal_by_value[payload]
        except KeyError as error:
            raise ValueError("operation does not belong to this link") from error
        previous_count = self._payload_counts[payload]
        payload_index.insert(operation_id)
        self._payload_counts[payload] = previous_count + 1
        if previous_count == 0:
            self._active_payload_fenwick.add(payload_ordinal, 1)
            self._payload_gcd_tree.set(payload_ordinal, payload)
        self._logical_count += 1
        self._total_payload_words += payload
        self._generation += 1

    def remove(self, operation_id: int) -> None:
        operation = self._operation(operation_id)
        payload = operation.payload_words
        try:
            payload_index = self._payload_indexes[payload]
            payload_ordinal = self._payload_ordinal_by_value[payload]
        except KeyError as error:
            raise ValueError("operation does not belong to this link") from error
        previous_count = self._payload_counts[payload]
        payload_index.remove(operation_id)
        updated_count = previous_count - 1
        self._payload_counts[payload] = updated_count
        if updated_count == 0:
            self._active_payload_fenwick.add(payload_ordinal, -1)
            self._payload_gcd_tree.set(payload_ordinal, 0)
        self._logical_count -= 1
        self._total_payload_words -= payload
        self._generation += 1
        if updated_count < 0 or self._logical_count < 0:
            raise AssertionError("ready-index count became negative")
        if (self._logical_count == 0) != (self.active_payload_count == 0):
            raise AssertionError("ready-index active payload aggregate diverged")

    def logical_facts(
        self,
        limits: PackingLimits,
    ) -> LogicalPackingFactsA12:
        if not isinstance(limits, PackingLimits):
            raise TypeError("limits must be PackingLimits")
        payload_gcd = self._payload_gcd_tree.aggregate
        if self._logical_count:
            if payload_gcd <= 0:
                raise AssertionError("nonempty ready index has zero payload GCD")
            scaled_capacity = self._capacity_words // payload_gcd
            scaled_total = self._total_payload_words // payload_gcd
            target_states = min(scaled_capacity, scaled_total) + 1
        else:
            payload_gcd = 1
            scaled_capacity = self._capacity_words
            scaled_total = 0
            target_states = 1
        transition_upper_bound = self._logical_count * target_states
        fallback_reason = None
        if self._capacity_words > limits.max_exact_capacity_words:
            fallback_reason = "capacity-limit"
        elif self._logical_count > limits.max_exact_items:
            fallback_reason = "item-limit"
        elif transition_upper_bound > limits.max_exact_transitions:
            fallback_reason = "transition-limit"
        return LogicalPackingFactsA12(
            item_count=self._logical_count,
            total_payload_words=self._total_payload_words,
            payload_gcd_words=payload_gcd,
            scaled_capacity_words=scaled_capacity,
            scaled_total_payload_words=scaled_total,
            exact_transition_upper_bound=transition_upper_bound,
            fallback_reason=fallback_reason,
        )

    def _bounded_view_with_facts(
        self,
        *,
        epoch: int,
        facts: LogicalPackingFactsA12,
    ) -> BoundedPackingViewA12:
        _require_nonnegative_int("epoch", epoch)
        if not isinstance(facts, LogicalPackingFactsA12):
            raise TypeError("facts must be LogicalPackingFactsA12")
        if facts.fallback_reason is not None:
            raise ValueError("logical A1.1 input is outside exact packing mode")
        per_payload_limits = tuple(
            (
                self._payload_values[ordinal],
                self._capacity_words // self._payload_values[ordinal],
            )
            for ordinal in self._active_payload_ordinals()
        )
        selected_ids: list[int] = []
        for payload, limit in per_payload_limits:
            selected_ids.extend(
                self._payload_indexes[payload].first_for_epoch(epoch, limit)
            )
        items_list: list[PackingItem] = []
        for operation_id in selected_ids:
            operation = self._operation(operation_id)
            items_list.append(
                PackingItem(
                    operation_id=operation_id,
                    operation_key=operation.key,
                    payload_words=operation.payload_words,
                    priority=(
                        -int(operation.earliest_epoch == epoch),
                        -operation.earliest_epoch,
                    ),
                )
            )
        items = tuple(sorted(items_list, key=lambda item: item.canonical_key))
        return BoundedPackingViewA12(
            epoch=epoch,
            capacity_words=self._capacity_words,
            items=items,
            per_payload_limits=per_payload_limits,
            logical_facts=facts,
            bound_item_count=self._bound_item_count,
        )

    def bounded_view(
        self,
        *,
        epoch: int,
        limits: PackingLimits,
    ) -> BoundedPackingViewA12:
        """Expose only active payload classes and their dominance prefixes."""

        facts = self.logical_facts(limits)
        return self._bounded_view_with_facts(epoch=epoch, facts=facts)

    def packing_decision(
        self,
        *,
        epoch: int,
        limits: PackingLimits | None = None,
    ) -> PackingDecisionA12:
        active_limits = limits or PackingLimits()
        facts = self.logical_facts(active_limits)
        if facts.fallback_reason is not None:
            return PackingDecisionA12(
                status="unsupported-a11-fallback",
                view=None,
                candidates=None,
                fallback_reason=facts.fallback_reason,
                legacy_mode_preserved=True,
            )
        view = self._bounded_view_with_facts(epoch=epoch, facts=facts)
        candidates = generate_pack_candidates(
            view.items,
            capacity_words=self._capacity_words,
            limits=active_limits,
        )
        if candidates.mode != EXACT_MODE:
            raise AssertionError("bounded exact view unexpectedly entered fallback")
        if (
            candidates.reachable_payload_count is not None
            and candidates.reachable_payload_count > self._capacity_words
        ):
            raise AssertionError("bounded exact frontier exceeds capacity states")
        return PackingDecisionA12(
            status="exact",
            view=view,
            candidates=candidates,
            fallback_reason=None,
            legacy_mode_preserved=True,
        )


@dataclass(frozen=True, slots=True)
class AdmissionCandidateA12:
    """One per-link pack presented to the unresolved injected admission layer."""

    candidate_id: int
    link: Link
    operation_ids: tuple[int, ...]
    value_ids: tuple[int, ...]
    payload_words: int
    due_operation_count: int
    due_payload_words: int
    maximum_earliest_epoch: int
    sum_earliest_epochs: int
    matching_priority: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class AdmissionMatchA12:
    """One injected admission decision with concrete named resources."""

    candidate_id: int
    sender_resource: str
    receiver_resource: str

    def __post_init__(self) -> None:
        _require_nonnegative_int("admission candidate_id", self.candidate_id)
        if not self.sender_resource or not self.receiver_resource:
            raise ValueError("admission match resources must be nonempty")


@dataclass(frozen=True, slots=True)
class AdmissionRequestA12:
    """Canonical slot frontier passed to an injected matching implementation."""

    epoch: int
    slot: int
    candidates: tuple[AdmissionCandidateA12, ...]
    profile: AbstractProfile
    sender_inventory: tuple[tuple[str, int], ...]
    receiver_inventory: tuple[tuple[str, int], ...]
    matching_boundary: str = A12_MATCHING_BOUNDARY


AdmissionSelectorA12 = Callable[
    [AdmissionRequestA12],
    tuple[AdmissionMatchA12, ...],
]


@dataclass(frozen=True, slots=True)
class InjectedAdmissionPolicyA12:
    """Explicit matching injection; this module supplies no default policy."""

    policy_id: str
    selector: AdmissionSelectorA12
    matching_boundary: str = A12_MATCHING_BOUNDARY

    def __post_init__(self) -> None:
        if not isinstance(self.policy_id, str) or not self.policy_id:
            raise ValueError("injected admission policy_id must be nonempty")
        if not callable(self.selector):
            raise TypeError("injected admission selector must be callable")
        if self.matching_boundary != A12_MATCHING_BOUNDARY:
            raise ValueError("injected admission changed the matching boundary")


@dataclass(frozen=True, slots=True)
class IncrementalSliceAuditA12:
    """Development counters; not the unresolved frozen 17-counter ledger."""

    prepared_problem_sha256: str
    admission_policy_id: str
    packing_call_count: int
    packing_logical_item_count: int
    packing_bounded_item_count: int
    peak_packing_logical_item_count: int
    peak_packing_bounded_item_count: int
    unsupported_fallback_count: int
    matching_injection_call_count: int
    matching_remediation_implemented: bool = False
    frozen_counter_ledger_claimed: bool = False
    scope: str = A12_INCREMENTAL_SLICE_SCOPE


@dataclass(slots=True)
class _AuditAccumulator:
    prepared_problem_sha256: str
    admission_policy_id: str
    packing_call_count: int = 0
    packing_logical_item_count: int = 0
    packing_bounded_item_count: int = 0
    peak_packing_logical_item_count: int = 0
    peak_packing_bounded_item_count: int = 0
    unsupported_fallback_count: int = 0
    matching_injection_call_count: int = 0

    def add_packing(self, decision: PackingDecisionA12) -> None:
        self.packing_call_count += 1
        if decision.status != "exact":
            self.unsupported_fallback_count += 1
            return
        assert decision.view is not None
        logical = decision.view.logical_facts.item_count
        bounded = len(decision.view.items)
        self.packing_logical_item_count += logical
        self.packing_bounded_item_count += bounded
        self.peak_packing_logical_item_count = max(
            self.peak_packing_logical_item_count,
            logical,
        )
        self.peak_packing_bounded_item_count = max(
            self.peak_packing_bounded_item_count,
            bounded,
        )

    def freeze(self) -> IncrementalSliceAuditA12:
        return IncrementalSliceAuditA12(
            prepared_problem_sha256=self.prepared_problem_sha256,
            admission_policy_id=self.admission_policy_id,
            packing_call_count=self.packing_call_count,
            packing_logical_item_count=self.packing_logical_item_count,
            packing_bounded_item_count=self.packing_bounded_item_count,
            peak_packing_logical_item_count=(self.peak_packing_logical_item_count),
            peak_packing_bounded_item_count=(self.peak_packing_bounded_item_count),
            unsupported_fallback_count=self.unsupported_fallback_count,
            matching_injection_call_count=self.matching_injection_call_count,
        )


@dataclass(frozen=True, slots=True)
class IncrementalSliceAttemptA12:
    """One verified schedule or bounded failure from this partial A1.2 slice."""

    status: str
    horizon: int
    schedule: ScheduleIR | None
    verification: VerificationReport | None
    failure: BackwardFailureTrace | None
    operation_count: int
    scheduled_operation_count: int
    audit: IncrementalSliceAuditA12
    scope: str = A12_INCREMENTAL_SLICE_SCOPE

    def __post_init__(self) -> None:
        if self.status not in {"feasible", "failed"}:
            raise ValueError("incremental A1.2 attempt status is invalid")
        if self.scope != A12_INCREMENTAL_SLICE_SCOPE:
            raise ValueError("incremental A1.2 attempt scope changed")
        if self.status == "feasible":
            if self.schedule is None or self.verification is None:
                raise ValueError("feasible incremental A1.2 attempt is incomplete")
            if self.failure is not None:
                raise ValueError("feasible incremental A1.2 attempt has a failure")
            if self.schedule.algorithm != A12_INCREMENTAL_SLICE_ALGORITHM:
                raise ValueError("incremental A1.2 schedule identity changed")
            if self.scheduled_operation_count != self.operation_count:
                raise ValueError("incremental A1.2 schedule omits operations")
        elif self.schedule is not None or self.verification is not None:
            raise ValueError("failed incremental A1.2 attempt has a schedule")
        elif self.failure is None:
            raise ValueError("failed incremental A1.2 attempt lacks a trace")


def _failure_trace(
    prepared: PreparedFixedTreeProblemA12,
    *,
    kind: str,
    message: str,
    horizon: int,
    epoch: int,
    remaining_operation_ids: tuple[int, ...],
    missed_operation_ids: tuple[int, ...],
    reverse_ready_count: int,
    memory_overflow_pes: tuple[int, ...] = (),
) -> BackwardFailureTrace:
    missed = tuple(
        prepared.operations[operation_id] for operation_id in missed_operation_ids
    )
    return BackwardFailureTrace(
        kind=kind,
        message=message,
        horizon=horizon,
        epoch=epoch,
        remaining_operation_count=len(remaining_operation_ids),
        reverse_ready_operation_count=reverse_ready_count,
        missed_operation_keys=tuple(
            operation.key for operation in sorted(missed, key=lambda entry: entry.key)
        ),
        missed_operation_links=tuple(sorted({operation.link for operation in missed})),
        missed_sender_pes=tuple(sorted({operation.sender_pe for operation in missed})),
        missed_receiver_pes=tuple(
            sorted({operation.receiver_pe for operation in missed})
        ),
        memory_overflow_pes=memory_overflow_pes,
    )


def _preflight_failure(
    prepared: PreparedFixedTreeProblemA12,
    horizon: int,
) -> BackwardFailureTrace | None:
    operation_ids = tuple(range(len(prepared.operations)))
    facts = prepared.preflight
    if facts.oversized_operation_ids:
        return _failure_trace(
            prepared,
            kind="preflight-payload",
            message="a fixed-tree operation exceeds maximum batch words",
            horizon=horizon,
            epoch=0,
            remaining_operation_ids=operation_ids,
            missed_operation_ids=facts.oversized_operation_ids,
            reverse_ready_count=0,
        )
    if facts.memory_overflow_pes:
        return _failure_trace(
            prepared,
            kind="preflight-memory",
            message="fixed-tree persistent residency exceeds profile memory",
            horizon=horizon,
            epoch=0,
            remaining_operation_ids=operation_ids,
            missed_operation_ids=(),
            reverse_ready_count=0,
            memory_overflow_pes=facts.memory_overflow_pes,
        )
    if prepared.operations and not facts.sender_inventory:
        return _failure_trace(
            prepared,
            kind="preflight-sender-resource",
            message="profile has no named sender resource",
            horizon=horizon,
            epoch=0,
            remaining_operation_ids=operation_ids,
            missed_operation_ids=operation_ids,
            reverse_ready_count=0,
        )
    if prepared.operations and not facts.receiver_inventory:
        return _failure_trace(
            prepared,
            kind="preflight-receiver-resource",
            message="profile has no named receiver resource",
            horizon=horizon,
            epoch=0,
            remaining_operation_ids=operation_ids,
            missed_operation_ids=operation_ids,
            reverse_ready_count=0,
        )
    return None


def _scheduler_pack_key(
    candidate: PackCandidate,
    operations: tuple[TreeOperation, ...],
    *,
    epoch: int,
) -> tuple[object, ...]:
    selected = tuple(
        operations[operation_id] for operation_id in candidate.operation_ids
    )
    due = tuple(
        operation for operation in selected if operation.earliest_epoch == epoch
    )
    return (
        -len(due),
        -sum(operation.payload_words for operation in due),
        candidate.unused_words,
        -sum(operation.earliest_epoch for operation in selected),
        -len(selected),
        candidate.operation_keys,
        candidate.operation_ids,
    )


def _admission_candidate(
    candidate_id: int,
    decision: PackingDecisionA12,
    operations: tuple[TreeOperation, ...],
    *,
    epoch: int,
) -> AdmissionCandidateA12:
    assert decision.candidates is not None
    if not decision.candidates.candidates:
        raise AssertionError("nonempty ready link produced no pack candidate")
    selected = min(
        decision.candidates.candidates,
        key=lambda candidate: _scheduler_pack_key(
            candidate,
            operations,
            epoch=epoch,
        ),
    )
    selected_operations = tuple(
        operations[operation_id] for operation_id in selected.operation_ids
    )
    due = tuple(
        operation
        for operation in selected_operations
        if operation.earliest_epoch == epoch
    )
    link = selected_operations[0].link
    return AdmissionCandidateA12(
        candidate_id=candidate_id,
        link=link,
        operation_ids=tuple(
            sorted(operation.operation_id for operation in selected_operations)
        ),
        value_ids=tuple(
            sorted(operation.value_id for operation in selected_operations)
        ),
        payload_words=sum(operation.payload_words for operation in selected_operations),
        due_operation_count=len(due),
        due_payload_words=sum(operation.payload_words for operation in due),
        maximum_earliest_epoch=max(
            operation.earliest_epoch for operation in selected_operations
        ),
        sum_earliest_epochs=sum(
            operation.earliest_epoch for operation in selected_operations
        ),
        matching_priority=(
            -len(due),
            -sum(operation.payload_words for operation in due),
            -max(operation.earliest_epoch for operation in selected_operations),
            -sum(operation.earliest_epoch for operation in selected_operations),
            -sum(operation.payload_words for operation in selected_operations),
            -len(selected_operations),
        ),
    )


def _validate_admission_matches(
    request: AdmissionRequestA12,
    matches: tuple[AdmissionMatchA12, ...],
) -> tuple[AdmissionMatchA12, ...]:
    if not isinstance(matches, tuple) or not all(
        isinstance(match, AdmissionMatchA12) for match in matches
    ):
        raise TypeError("injected admission must return AdmissionMatchA12 tuple")
    canonical = tuple(sorted(matches, key=lambda match: match.candidate_id))
    if canonical != matches:
        raise ValueError("injected admission matches are not canonical")
    candidate_by_id = {
        candidate.candidate_id: candidate for candidate in request.candidates
    }
    if len(matches) != len({match.candidate_id for match in matches}):
        raise ValueError("injected admission repeats a candidate")
    if any(match.candidate_id not in candidate_by_id for match in matches):
        raise ValueError("injected admission selected an unknown candidate")

    outgoing: dict[int, int] = defaultdict(int)
    incoming: dict[int, int] = defaultdict(int)
    sender_uses: dict[tuple[int, str], int] = defaultdict(int)
    receiver_uses: dict[tuple[int, str], int] = defaultdict(int)
    send_caps = dict(request.sender_inventory)
    receive_caps = dict(request.receiver_inventory)
    for match in matches:
        candidate = candidate_by_id[match.candidate_id]
        sender, receiver = candidate.link
        outgoing[sender] += 1
        incoming[receiver] += 1
        sender_uses[(sender, match.sender_resource)] += 1
        receiver_uses[(receiver, match.receiver_resource)] += 1
        if match.sender_resource not in send_caps:
            raise ValueError("injected admission used an unknown sender resource")
        if match.receiver_resource not in receive_caps:
            raise ValueError("injected admission used an unknown receiver resource")
        if (
            outgoing[sender] > request.profile.max_outgoing_batches_per_pe_slot
            or incoming[receiver] > request.profile.max_incoming_batches_per_pe_slot
            or sender_uses[(sender, match.sender_resource)]
            > send_caps[match.sender_resource]
            or receiver_uses[(receiver, match.receiver_resource)]
            > receive_caps[match.receiver_resource]
        ):
            raise ValueError("injected admission exceeds abstract resources")
    return canonical


def _failed_attempt(
    prepared: PreparedFixedTreeProblemA12,
    *,
    horizon: int,
    scheduled_count: int,
    failure: BackwardFailureTrace,
    audit: _AuditAccumulator,
) -> IncrementalSliceAttemptA12:
    return IncrementalSliceAttemptA12(
        status="failed",
        horizon=horizon,
        schedule=None,
        verification=None,
        failure=failure,
        operation_count=len(prepared.operations),
        scheduled_operation_count=scheduled_count,
        audit=audit.freeze(),
    )


def attempt_prepared_fixed_tree_horizon_a12(
    prepared: PreparedFixedTreeProblemA12,
    *,
    horizon: int,
    admission: InjectedAdmissionPolicyA12,
    packing_limits: PackingLimits | None = None,
) -> IncrementalSliceAttemptA12:
    """Run the exact preparation/deadline/packing slice with injected admission."""

    if not isinstance(prepared, PreparedFixedTreeProblemA12):
        raise TypeError("prepared must be PreparedFixedTreeProblemA12")
    if not _is_int(horizon) or horizon < 0:
        raise ValueError("horizon must be a nonnegative integer")
    if horizon > MAX_IR_EPOCHS:
        raise ValueError("horizon exceeds the v1 schedule epoch limit")
    if not isinstance(admission, InjectedAdmissionPolicyA12):
        raise TypeError("admission must be InjectedAdmissionPolicyA12")
    limits = packing_limits or DEFAULT_A11_PACKING_LIMITS
    if not isinstance(limits, PackingLimits):
        raise TypeError("packing_limits must be PackingLimits")
    audit = _AuditAccumulator(
        prepared_problem_sha256=prepared.prepared_problem_sha256,
        admission_policy_id=admission.policy_id,
    )
    preflight = _preflight_failure(prepared, horizon)
    if preflight is not None:
        return _failed_attempt(
            prepared,
            horizon=horizon,
            scheduled_count=0,
            failure=preflight,
            audit=audit,
        )

    deadlines = DeadlineBucketsA12(prepared)
    unscheduled_child_count = list(prepared.initial_unscheduled_child_counts)
    ready_indexes = tuple(
        LinkReadyIndexA12.from_prepared(
            prepared,
            link_ordinal=link_ordinal,
        )
        for link_ordinal in range(len(prepared.links))
    )
    active_link_index = ActiveLinkIndexA12(prepared.links)
    reverse_ready_count = 0
    for operation_id in prepared.initial_leaf_operation_ids:
        link_ordinal = prepared.link_ordinals_by_operation[operation_id]
        ready_index = ready_indexes[link_ordinal]
        was_empty = ready_index.ready_count == 0
        ready_index.insert(operation_id)
        reverse_ready_count += 1
        if was_empty:
            active_link_index.activate_ordinal(link_ordinal)

    batches: list[TransferBatch] = []
    scheduled_count = 0
    for epoch in range(horizon - 1, -1, -1):
        greatest = deadlines.greatest_live_deadline
        if greatest is not None and greatest > epoch:
            remaining_ids = deadlines.all_live_operation_ids()
            failure = _failure_trace(
                prepared,
                kind="earliest-window-missed",
                message=(
                    "an unscheduled operation is past its backward placement window"
                ),
                horizon=horizon,
                epoch=epoch,
                remaining_operation_ids=remaining_ids,
                missed_operation_ids=deadlines.live_operation_ids_after(epoch),
                reverse_ready_count=reverse_ready_count,
            )
            return _failed_attempt(
                prepared,
                horizon=horizon,
                scheduled_count=scheduled_count,
                failure=failure,
                audit=audit,
            )

        selected_this_epoch: list[int] = []
        for slot in range(prepared.profile.slots_per_epoch):
            active_link_ordinals = active_link_index.active_ordinals()
            if not active_link_ordinals:
                break
            candidates: list[AdmissionCandidateA12] = []
            unsupported_link: Link | None = None
            for candidate_id, link_ordinal in enumerate(active_link_ordinals):
                link = prepared.links[link_ordinal]
                decision = ready_indexes[link_ordinal].packing_decision(
                    epoch=epoch,
                    limits=limits,
                )
                audit.add_packing(decision)
                if decision.status != "exact":
                    unsupported_link = link
                    break
                candidates.append(
                    _admission_candidate(
                        candidate_id,
                        decision,
                        prepared.operations,
                        epoch=epoch,
                    )
                )
            if unsupported_link is not None:
                remaining_ids = deadlines.all_live_operation_ids()
                missed_ids = tuple(
                    operation_id
                    for operation_id in remaining_ids
                    if prepared.links_by_operation[operation_id] == unsupported_link
                )
                failure = _failure_trace(
                    prepared,
                    kind="a11-packing-fallback-unsupported",
                    message=(
                        "logical A1.1 packing fallback is outside this exact "
                        "A1.2 remediation slice"
                    ),
                    horizon=horizon,
                    epoch=epoch,
                    remaining_operation_ids=remaining_ids,
                    missed_operation_ids=missed_ids,
                    reverse_ready_count=reverse_ready_count,
                )
                return _failed_attempt(
                    prepared,
                    horizon=horizon,
                    scheduled_count=scheduled_count,
                    failure=failure,
                    audit=audit,
                )
            request = AdmissionRequestA12(
                epoch=epoch,
                slot=slot,
                candidates=tuple(candidates),
                profile=prepared.profile,
                sender_inventory=prepared.preflight.sender_inventory,
                receiver_inventory=prepared.preflight.receiver_inventory,
            )
            audit.matching_injection_call_count += 1
            matches = _validate_admission_matches(
                request,
                admission.selector(request),
            )
            if not matches:
                break
            candidate_by_id = {
                candidate.candidate_id: candidate for candidate in request.candidates
            }
            for match in matches:
                candidate = candidate_by_id[match.candidate_id]
                batches.append(
                    TransferBatch(
                        epoch=epoch,
                        slot=slot,
                        sender_pe=candidate.link[0],
                        receiver_pe=candidate.link[1],
                        value_ids=candidate.value_ids,
                        send_resource=match.sender_resource,
                        receive_resource=match.receiver_resource,
                    )
                )
                for operation_id in candidate.operation_ids:
                    if not deadlines.is_live(operation_id):
                        raise AssertionError(
                            "injected admission repeated a scheduled operation"
                        )
                    link_ordinal = prepared.link_ordinals_by_operation[operation_id]
                    ready_index = ready_indexes[link_ordinal]
                    ready_index.remove(operation_id)
                    reverse_ready_count -= 1
                    if reverse_ready_count < 0:
                        raise AssertionError("reverse-ready count became negative")
                    if ready_index.ready_count == 0:
                        active_link_index.deactivate_ordinal(link_ordinal)
                    deadlines.remove(operation_id)
                    selected_this_epoch.append(operation_id)
                    scheduled_count += 1

        greatest = deadlines.greatest_live_deadline
        if greatest is not None and greatest >= epoch:
            remaining_ids = deadlines.all_live_operation_ids()
            failure = _failure_trace(
                prepared,
                kind="earliest-window-missed",
                message="slot resources left a due operation unscheduled",
                horizon=horizon,
                epoch=epoch,
                remaining_operation_ids=remaining_ids,
                missed_operation_ids=(deadlines.live_operation_ids_at_or_after(epoch)),
                reverse_ready_count=reverse_ready_count,
            )
            return _failed_attempt(
                prepared,
                horizon=horizon,
                scheduled_count=scheduled_count,
                failure=failure,
                audit=audit,
            )
        if deadlines.live_count and not selected_this_epoch:
            remaining_ids = deadlines.all_live_operation_ids()
            failure = _failure_trace(
                prepared,
                kind="reverse-frontier-stalled",
                message=("no reverse-ready operation acquired abstract slot resources"),
                horizon=horizon,
                epoch=epoch,
                remaining_operation_ids=remaining_ids,
                missed_operation_ids=remaining_ids,
                reverse_ready_count=reverse_ready_count,
            )
            return _failed_attempt(
                prepared,
                horizon=horizon,
                scheduled_count=scheduled_count,
                failure=failure,
                audit=audit,
            )

        newly_ready: set[int] = set()
        for operation_id in sorted(selected_this_epoch):
            parent = prepared.parents_by_operation[operation_id]
            if parent is None:
                continue
            unscheduled_child_count[parent] -= 1
            if unscheduled_child_count[parent] < 0:
                raise AssertionError("reverse child count became negative")
            if unscheduled_child_count[parent] == 0:
                if not deadlines.is_live(parent):
                    raise AssertionError("completed parent became reverse ready")
                newly_ready.add(parent)
        for operation_id in sorted(newly_ready):
            link_ordinal = prepared.link_ordinals_by_operation[operation_id]
            ready_index = ready_indexes[link_ordinal]
            was_empty = ready_index.ready_count == 0
            ready_index.insert(operation_id)
            reverse_ready_count += 1
            if was_empty:
                active_link_index.activate_ordinal(link_ordinal)
        if not deadlines.live_count:
            break

    if deadlines.live_count:
        remaining_ids = deadlines.all_live_operation_ids()
        failure = _failure_trace(
            prepared,
            kind="horizon-exhausted",
            message="bounded horizon ended before all operations were scheduled",
            horizon=horizon,
            epoch=horizon,
            remaining_operation_ids=remaining_ids,
            missed_operation_ids=remaining_ids,
            reverse_ready_count=reverse_ready_count,
        )
        return _failed_attempt(
            prepared,
            horizon=horizon,
            scheduled_count=scheduled_count,
            failure=failure,
            audit=audit,
        )

    if reverse_ready_count != 0:
        raise AssertionError("reverse-ready count survived successful teardown")
    active_link_index.assert_empty()
    if any(index.ready_count for index in ready_indexes):
        raise AssertionError("ready link index survived successful teardown")

    minimum_epoch = min((batch.epoch for batch in batches), default=0)
    occupied_epochs = tuple(sorted({batch.epoch for batch in batches}))
    if occupied_epochs and occupied_epochs != tuple(
        range(occupied_epochs[0], occupied_epochs[-1] + 1)
    ):
        raise AssertionError("incremental schedule epochs are not dense")
    canonical_batches = tuple(
        sorted(
            (replace(batch, epoch=batch.epoch - minimum_epoch) for batch in batches),
            key=lambda batch: batch.sort_key,
        )
    )
    schedule = ScheduleIR(
        workload=prepared.workload,
        trees=prepared.trees,
        batches=canonical_batches,
        abstract_profile_sha256=prepared.abstract_profile_sha256,
        algorithm=A12_INCREMENTAL_SLICE_ALGORITHM,
        provenance=tuple(
            sorted(
                (
                    ("a11_baseline_algorithm", BACKWARD_FRONTIER_ALGORITHM),
                    ("admission_policy", admission.policy_id),
                    ("canonical_epoch_shift", str(minimum_epoch)),
                    ("matching_boundary", A12_MATCHING_BOUNDARY),
                    ("packing_algorithm", A12_BOUNDED_PACKING_ALGORITHM),
                    ("packing_baseline_algorithm", PACKING_ALGORITHM),
                    (
                        "prepared_problem_sha256",
                        prepared.prepared_problem_sha256,
                    ),
                    ("requested_horizon", str(horizon)),
                    ("search_direction", "backward-alap"),
                )
            )
        ),
    )
    verification = verify_schedule(schedule, profile=prepared.profile)
    return IncrementalSliceAttemptA12(
        status="feasible",
        horizon=horizon,
        schedule=schedule,
        verification=verification,
        failure=None,
        operation_count=len(prepared.operations),
        scheduled_operation_count=scheduled_count,
        audit=audit.freeze(),
    )


__all__ = [
    "A12_BOUNDED_PACKING_ALGORITHM",
    "A12_INCREMENTAL_SLICE_ALGORITHM",
    "A12_INCREMENTAL_SLICE_SCOPE",
    "A12_MATCHING_BOUNDARY",
    "ActiveLinkIndexA12",
    "AdmissionCandidateA12",
    "AdmissionMatchA12",
    "AdmissionRequestA12",
    "BoundedPackingViewA12",
    "DeadlineBucketsA12",
    "IncrementalSliceAttemptA12",
    "InjectedAdmissionPolicyA12",
    "LinkReadyIndexA12",
    "LogicalPackingFactsA12",
    "PackingDecisionA12",
    "PreparedFixedTreeProblemA12",
    "PreflightFactsA12",
    "ReadyClassMetadataA12",
    "attempt_prepared_fixed_tree_horizon_a12",
    "prepare_fixed_tree_problem_a12",
]
