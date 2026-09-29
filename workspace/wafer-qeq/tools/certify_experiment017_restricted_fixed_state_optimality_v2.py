"""Independent privacy-v2 analytical certificates for Experiment 017 design S.

This module never imports or invokes the production fixed-tree solver,
optimizer, or either development certifier.  It accepts an S shard only after
the outcome-independent frozen-cell validator has accepted it, then repeats the
schedule, tree, workload, and abstract-profile checks locally.

For a legal fixed-tree schedule, three universal lower bounds are sufficient
for the registered five-field scientific objective:

* occupied epochs are at least the maximum root-to-terminal tree depth;
* each directed edge needs at least ceil(total edge payload / batch capacity)
  batches, and their sum lower-bounds total launched batches;
* the maximum of those edge bounds lower-bounds maximum directed-link batches.

Payload-word hops and transit-resident words are fixed by the frozen workload
and trees.  A retained legal schedule attaining all five values is therefore
scientifically optimal without trusting the production search.  Canonical
state bytes remain an identity/tie-break field; their global minimality is not
certified here.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
import hashlib
import json
from typing import Any

from tools import verify_experiment017_primary_sham_causal_shards_v2 as shard_validator


PROOF_SCHEMA = (
    "waferqeq.experiment017-restricted-fixed-state-analytical-optimality-proof"
)
PROOF_VERSION = 2
PROOF_SCOPE = "sha256-of-canonical-ascii-json-of-record-field-v1"
SCIENTIFIC_FIELDS = (
    "occupied_epochs",
    "launched_batches",
    "maximum_directed_link_batches",
    "payload_word_hops",
    "transit_resident_words",
)
CLAIM_BOUNDARY = {
    "analytical_lower_bounds_independent_of_production_solver": True,
    "canonical_state_byte_minimality_certified": False,
    "compiler_or_csl_execution_certified": False,
    "fabric_simulator_execution_certified": False,
    "fixed_tree_five_field_scientific_optimality_certified": True,
    "physical_wse3_execution_certified": False,
    "global_variable_tree_optimality_certified": False,
    "production_solver_or_optimizer_invoked": False,
    "runtime_execution_certified": False,
    "schedule_legality_and_resource_semantics_rechecked": True,
    "scientific_wall_time_or_throughput_certified": False,
    "self_hash_establishes_authenticity": False,
}


class RestrictedFixedStateOptimalityError(ValueError):
    """Raised when an S shard cannot receive the analytical certificate."""


def _fail(message: str) -> None:
    raise RestrictedFixedStateOptimalityError(message)


def _canonical_json_bytes(value: object) -> bytes:
    try:
        text = json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        )
    except (TypeError, ValueError) as error:
        raise RestrictedFixedStateOptimalityError(
            "record is not canonical-JSON serializable"
        ) from error
    return text.encode("ascii")


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_record(value: object) -> str:
    return _sha256_bytes(_canonical_json_bytes(value))


def _require_exact_dict(
    value: object,
    keys: set[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict or set(value) != keys:
        _fail(f"{context} is not the exact required object")
    return value


def _require_list(value: object, *, context: str) -> list[Any]:
    if type(value) is not list:
        _fail(f"{context} is not an exact list")
    return value


def _require_nonnegative(value: object, *, context: str) -> int:
    if type(value) is not int or value < 0:
        _fail(f"{context} is not a nonnegative exact integer")
    return value


def _require_positive(value: object, *, context: str) -> int:
    if type(value) is not int or value <= 0:
        _fail(f"{context} is not a positive exact integer")
    return value


def _require_sha256(value: object, *, context: str) -> str:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        _fail(f"{context} is not a lowercase SHA-256 digest")
    return value


def _profile_from_cell(cell: Mapping[str, Any]) -> dict[str, Any]:
    parameters = _require_exact_dict(
        cell.get("parameters"),
        {"a", "b", "c"},
        context="frozen S parameters",
    )
    a, b, c = (
        _require_positive(parameters[name], context=f"frozen S parameters.{name}")
        for name in ("a", "b", "c")
    )
    payload_words = _require_positive(
        cell.get("payload_words"),
        context="frozen S payload_words",
    )
    capacity_factor = cell.get("capacity_factor")
    if type(capacity_factor) is not int or capacity_factor not in {1, 2}:
        _fail("frozen S capacity factor is not exact p or 2p")
    expected_capacity_id = "p" if capacity_factor == 1 else "2p"
    if cell.get("capacity_id") != expected_capacity_id:
        _fail("frozen S capacity ID and factor differ")
    return {
        "kind": "abstract-profile",
        "max_batch_words": capacity_factor * payload_words,
        "max_incoming_batches_per_pe_slot": 1,
        "max_outgoing_batches_per_pe_slot": 1,
        "max_resident_words_per_pe": 4 * payload_words,
        "profile_id": (
            "experiment017-rectilinear-source-probe-"
            f"a{a}-b{b}-c{c}-p{payload_words}-capacity-{capacity_factor}p"
        ),
        "resource_capacities": {
            "receiver:recv0": 1,
            "sender:send0": 1,
        },
        "schema": "waferqeq.abstract-link-slot-profile",
        "slots_per_epoch": 1,
        "version": 1,
    }


def _fixed_tree_sha256(
    workload: Mapping[str, Any],
    trees: list[Any],
) -> str:
    return _sha256_record(
        {
            "schema": "waferqeq.fixed-multicast-trees",
            "trees": trees,
            "version": 1,
            "workload_sha256": _sha256_record(workload),
        }
    )


def _validate_workload(
    value: object,
    *,
    expected_payload_words: int,
) -> tuple[dict[str, Any], int]:
    workload = _require_exact_dict(
        value,
        {"demands", "kind", "label", "mesh", "provenance", "schema", "version"},
        context="analytical workload",
    )
    mesh = _require_exact_dict(
        workload["mesh"],
        {"height", "width"},
        context="analytical workload mesh",
    )
    width = _require_positive(mesh["width"], context="analytical mesh width")
    height = _require_positive(mesh["height"], context="analytical mesh height")
    if (
        workload["schema"] != "waferqeq.wse-multicast-workload"
        or workload["version"] != 1
        or workload["kind"] != "workload"
        or type(workload["label"]) is not str
        or not workload["label"]
        or type(workload["provenance"]) is not dict
    ):
        _fail("analytical workload identity changed")
    demands = _require_list(workload["demands"], context="analytical demands")
    if len(demands) != 2:
        _fail("Experiment 017 S must contain exactly two demands")
    pe_count = width * height
    for value_id, raw_demand in enumerate(demands):
        demand = _require_exact_dict(
            raw_demand,
            {"payload_words", "source_pe", "terminal_pes", "value_id"},
            context=f"analytical demand {value_id}",
        )
        terminals = _require_list(
            demand["terminal_pes"],
            context=f"analytical demand {value_id} terminals",
        )
        if (
            demand["value_id"] != value_id
            or type(demand["source_pe"]) is not int
            or not 0 <= demand["source_pe"] < pe_count
            or demand["payload_words"] != expected_payload_words
            or not terminals
            or any(type(pe) is not int or not 0 <= pe < pe_count for pe in terminals)
            or terminals != sorted(set(terminals))
            or demand["source_pe"] not in terminals
        ):
            _fail(f"analytical demand {value_id} differs from frozen S workload")
    return workload, pe_count


def _adjacent(sender: int, receiver: int, *, width: int) -> bool:
    sender_x, sender_y = sender % width, sender // width
    receiver_x, receiver_y = receiver % width, receiver // width
    return abs(sender_x - receiver_x) + abs(sender_y - receiver_y) == 1


def _validate_trees(
    value: object,
    *,
    workload: Mapping[str, Any],
    pe_count: int,
) -> tuple[list[dict[str, Any]], list[set[int]], int]:
    trees = _require_list(value, context="analytical trees")
    demands = workload["demands"]
    if len(trees) != len(demands):
        _fail("analytical tree denominator differs from demands")
    width = workload["mesh"]["width"]
    tree_nodes: list[set[int]] = []
    maximum_terminal_depth = 0
    for value_id, (raw_tree, demand) in enumerate(zip(trees, demands, strict=True)):
        tree = _require_exact_dict(
            raw_tree,
            {"edges", "root_pe", "terminal_pes", "value_id"},
            context=f"analytical tree {value_id}",
        )
        edges = _require_list(
            tree["edges"],
            context=f"analytical tree {value_id} edges",
        )
        terminals = _require_list(
            tree["terminal_pes"],
            context=f"analytical tree {value_id} terminals",
        )
        root = tree["root_pe"]
        if (
            tree["value_id"] != value_id
            or root != demand["source_pe"]
            or terminals != demand["terminal_pes"]
            or type(root) is not int
            or not 0 <= root < pe_count
        ):
            _fail(f"analytical tree {value_id} differs from its demand")
        parsed: list[tuple[int, int]] = []
        parents: dict[int, int] = {}
        children: dict[int, list[int]] = {}
        nodes = {root}
        for edge_index, edge in enumerate(edges):
            if (
                type(edge) is not list
                or len(edge) != 2
                or any(type(pe) is not int or not 0 <= pe < pe_count for pe in edge)
            ):
                _fail(f"analytical tree {value_id} edge {edge_index} changed shape")
            sender, receiver = edge
            if (
                sender == receiver
                or receiver == root
                or receiver in parents
                or not _adjacent(sender, receiver, width=width)
            ):
                _fail(f"analytical tree {value_id} is not a legal mesh arborescence")
            parents[receiver] = sender
            children.setdefault(sender, []).append(receiver)
            nodes.update((sender, receiver))
            parsed.append((sender, receiver))
        if parsed != sorted(set(parsed)) or len(parsed) != len(nodes) - 1:
            _fail(f"analytical tree {value_id} is noncanonical or not an arborescence")
        reached = {root}
        depths = {root: 0}
        frontier = [root]
        while frontier:
            sender = frontier.pop()
            for receiver in children.get(sender, []):
                if receiver in reached:
                    _fail(f"analytical tree {value_id} contains a directed cycle")
                reached.add(receiver)
                depths[receiver] = depths[sender] + 1
                frontier.append(receiver)
        if reached != nodes or not set(terminals).issubset(reached):
            _fail(f"analytical tree {value_id} is disconnected or misses a terminal")
        leaves = {node for node in nodes if not children.get(node)}
        if not leaves.issubset(set(terminals)):
            _fail(f"analytical tree {value_id} contains a dead nonterminal branch")
        maximum_terminal_depth = max(
            maximum_terminal_depth,
            max(depths[terminal] for terminal in terminals),
        )
        tree_nodes.append(nodes)
    return trees, tree_nodes, maximum_terminal_depth


def _validate_schedule_and_measure(
    value: object,
    *,
    cell: Mapping[str, Any],
) -> dict[str, Any]:
    schedule = _require_exact_dict(
        value,
        {
            "abstract_profile_sha256",
            "algorithm",
            "batches",
            "kind",
            "provenance",
            "schema",
            "trees",
            "version",
            "workload",
            "workload_sha256",
        },
        context="analytical schedule",
    )
    if (
        schedule["schema"] != "waferqeq.wse-multicast-schedule"
        or schedule["version"] != 1
        or schedule["kind"] != "schedule"
        or type(schedule["algorithm"]) is not str
        or not schedule["algorithm"]
        or type(schedule["provenance"]) is not dict
    ):
        _fail("analytical schedule identity changed")
    payload_words = _require_positive(
        cell.get("payload_words"),
        context="frozen S payload_words",
    )
    workload, pe_count = _validate_workload(
        schedule["workload"],
        expected_payload_words=payload_words,
    )
    workload_sha256 = _sha256_record(workload)
    if (
        schedule["workload_sha256"] != workload_sha256
        or cell.get("workload_sha256") != workload_sha256
    ):
        _fail("analytical workload differs from the frozen S cell")
    trees, tree_nodes, maximum_terminal_depth = _validate_trees(
        schedule["trees"],
        workload=workload,
        pe_count=pe_count,
    )
    fixed_tree_sha256 = _fixed_tree_sha256(workload, trees)
    if cell.get("sham_fixed_tree_sha256") != fixed_tree_sha256:
        _fail("analytical trees differ from the frozen S cell")
    profile = _profile_from_cell(cell)
    profile_sha256 = _sha256_record(profile)
    if schedule["abstract_profile_sha256"] != profile_sha256:
        _fail("analytical schedule differs from the frozen S abstract profile")

    batches = _require_list(schedule["batches"], context="analytical batches")
    demands = workload["demands"]
    width = workload["mesh"]["width"]
    tree_edges = {
        (tree["value_id"], sender, receiver)
        for tree in trees
        for sender, receiver in tree["edges"]
    }
    scheduled_edges: Counter[tuple[int, int, int]] = Counter()
    batches_by_epoch: dict[int, list[dict[str, Any]]] = {}
    batches_by_step: dict[tuple[int, int], list[dict[str, Any]]] = {}
    batch_keys: list[tuple[object, ...]] = []
    directed_link_counts: Counter[tuple[int, int]] = Counter()
    for batch_index, raw_batch in enumerate(batches):
        batch = _require_exact_dict(
            raw_batch,
            {
                "epoch",
                "receiver_pe",
                "receive_resource",
                "sender_pe",
                "send_resource",
                "slot",
                "value_ids",
            },
            context=f"analytical batch {batch_index}",
        )
        epoch = _require_nonnegative(
            batch["epoch"],
            context=f"analytical batch {batch_index} epoch",
        )
        slot = _require_nonnegative(
            batch["slot"],
            context=f"analytical batch {batch_index} slot",
        )
        sender = _require_nonnegative(
            batch["sender_pe"],
            context=f"analytical batch {batch_index} sender",
        )
        receiver = _require_nonnegative(
            batch["receiver_pe"],
            context=f"analytical batch {batch_index} receiver",
        )
        values = _require_list(
            batch["value_ids"],
            context=f"analytical batch {batch_index} values",
        )
        if (
            sender >= pe_count
            or receiver >= pe_count
            or sender == receiver
            or not _adjacent(sender, receiver, width=width)
            or not values
            or any(
                type(value_id) is not int or not 0 <= value_id < len(trees)
                for value_id in values
            )
            or values != sorted(set(values))
            or type(batch["send_resource"]) is not str
            or not batch["send_resource"]
            or type(batch["receive_resource"]) is not str
            or not batch["receive_resource"]
        ):
            _fail(f"analytical batch {batch_index} changed shape or mesh legality")
        words = 0
        for value_id in values:
            edge = (value_id, sender, receiver)
            if edge not in tree_edges:
                _fail(f"analytical batch {batch_index} uses an edge outside its tree")
            scheduled_edges[edge] += 1
            words += demands[value_id]["payload_words"]
        if slot >= profile["slots_per_epoch"]:
            _fail(f"analytical batch {batch_index} exceeds the slot profile")
        if words > profile["max_batch_words"]:
            _fail(f"analytical batch {batch_index} exceeds batch payload capacity")
        send_name = f"sender:{batch['send_resource']}"
        receive_name = f"receiver:{batch['receive_resource']}"
        capacities = profile["resource_capacities"]
        if send_name not in capacities or receive_name not in capacities:
            _fail(f"analytical batch {batch_index} names an unknown resource")
        key = (
            epoch,
            slot,
            sender,
            receiver,
            tuple(values),
            batch["send_resource"],
            batch["receive_resource"],
        )
        batch_keys.append(key)
        batches_by_epoch.setdefault(epoch, []).append(batch)
        batches_by_step.setdefault((epoch, slot), []).append(batch)
        directed_link_counts[(sender, receiver)] += 1
    if batch_keys != sorted(set(batch_keys)):
        _fail("analytical batches are not canonical and unique")
    if scheduled_edges != Counter({edge: 1 for edge in tree_edges}):
        _fail("analytical schedule does not cover every exact tree edge once")
    occupied_epoch_ids = sorted(batches_by_epoch)
    if occupied_epoch_ids != list(range(len(occupied_epoch_ids))):
        _fail("analytical occupied epochs are not contiguous from zero")

    resident: list[set[int]] = [set() for _ in range(pe_count)]
    for demand in demands:
        resident[demand["source_pe"]].add(demand["value_id"])
    for epoch in occupied_epoch_ids:
        epoch_start = tuple(frozenset(values) for values in resident)
        additions: set[tuple[int, int]] = set()
        for batch in batches_by_epoch[epoch]:
            for value_id in batch["value_ids"]:
                if value_id not in epoch_start[batch["sender_pe"]]:
                    _fail("analytical downstream edge launches before value residency")
                delivery = (batch["receiver_pe"], value_id)
                if (
                    value_id in epoch_start[batch["receiver_pe"]]
                    or delivery in additions
                ):
                    _fail("analytical schedule duplicates a same-epoch value delivery")
                additions.add(delivery)
        for receiver, value_id in additions:
            resident[receiver].add(value_id)
    for demand, expected_nodes in zip(demands, tree_nodes, strict=True):
        observed_nodes = {
            pe for pe, values in enumerate(resident) if demand["value_id"] in values
        }
        if observed_nodes != expected_nodes:
            _fail("analytical final residency differs from the exact tree")

    capacities = profile["resource_capacities"]
    for step, step_batches in batches_by_step.items():
        directed_links: set[tuple[int, int]] = set()
        resource_uses: Counter[tuple[int, str]] = Counter()
        outgoing: Counter[int] = Counter()
        incoming: Counter[int] = Counter()
        for batch in step_batches:
            link = (batch["sender_pe"], batch["receiver_pe"])
            if link in directed_links:
                _fail(f"analytical step {step} reuses a directed link")
            directed_links.add(link)
            send_name = f"sender:{batch['send_resource']}"
            receive_name = f"receiver:{batch['receive_resource']}"
            resource_uses[(batch["sender_pe"], send_name)] += 1
            resource_uses[(batch["receiver_pe"], receive_name)] += 1
            outgoing[batch["sender_pe"]] += 1
            incoming[batch["receiver_pe"]] += 1
        if any(
            count > capacities[name] for (_pe, name), count in resource_uses.items()
        ):
            _fail(f"analytical step {step} exceeds a named resource")
        if (
            outgoing
            and max(outgoing.values()) > profile["max_outgoing_batches_per_pe_slot"]
        ):
            _fail(f"analytical step {step} exceeds outgoing capacity")
        if (
            incoming
            and max(incoming.values()) > profile["max_incoming_batches_per_pe_slot"]
        ):
            _fail(f"analytical step {step} exceeds incoming capacity")
    maximum_resident_words = max(
        (
            sum(demands[value_id]["payload_words"] for value_id in values)
            for values in resident
        ),
        default=0,
    )
    if maximum_resident_words > profile["max_resident_words_per_pe"]:
        _fail("analytical final residency exceeds the frozen word capacity")

    edge_payloads: dict[tuple[int, int], list[int]] = {}
    for tree in trees:
        value_id = tree["value_id"]
        for sender, receiver in tree["edges"]:
            edge_payloads.setdefault((sender, receiver), []).append(value_id)
    edge_lower_bounds = []
    for (sender, receiver), value_ids in sorted(edge_payloads.items()):
        total_payload = sum(
            demands[value_id]["payload_words"] for value_id in value_ids
        )
        minimum_batches = (total_payload + profile["max_batch_words"] - 1) // profile[
            "max_batch_words"
        ]
        edge_lower_bounds.append(
            {
                "directed_edge": [sender, receiver],
                "minimum_batch_count": minimum_batches,
                "total_payload_words": total_payload,
                "value_ids": sorted(value_ids),
            }
        )
    batch_lower_bound = sum(item["minimum_batch_count"] for item in edge_lower_bounds)
    link_lower_bound = max(
        (item["minimum_batch_count"] for item in edge_lower_bounds),
        default=0,
    )
    occupied_epochs = max((batch["epoch"] for batch in batches), default=-1) + 1
    launched_batches = len(batches)
    maximum_directed_link_batches = max(directed_link_counts.values(), default=0)
    payload_word_hops = sum(
        demand["payload_words"] * len(tree["edges"])
        for demand, tree in zip(demands, trees, strict=True)
    )
    transit_resident_words = sum(
        demand["payload_words"] * len(nodes - set(demand["terminal_pes"]))
        for demand, nodes in zip(demands, tree_nodes, strict=True)
    )
    return {
        "abstract_profile": profile,
        "abstract_profile_sha256": profile_sha256,
        "edge_batch_lower_bounds": edge_lower_bounds,
        "fixed_tree_sha256": fixed_tree_sha256,
        "fixed_terms": {
            "payload_word_hops": payload_word_hops,
            "transit_resident_words": transit_resident_words,
        },
        "lower_bounds": {
            "launched_batches": batch_lower_bound,
            "maximum_directed_link_batches": link_lower_bound,
            "occupied_epochs": maximum_terminal_depth,
        },
        "measured": {
            "launched_batches": launched_batches,
            "maximum_directed_link_batches": maximum_directed_link_batches,
            "occupied_epochs": occupied_epochs,
            "payload_word_hops": payload_word_hops,
            "transit_resident_words": transit_resident_words,
        },
        "schedule_sha256": _sha256_record(schedule),
        "workload_sha256": workload_sha256,
    }


def _validate_retained_objective(
    value: object,
    *,
    schedule: Mapping[str, Any],
    measured: Mapping[str, int],
) -> dict[str, Any]:
    objective = _require_exact_dict(
        value,
        {
            "canonical_state_hex",
            "canonical_state_sha256",
            "launched_batches",
            "maximum_directed_link_batches",
            "occupied_epochs",
            "payload_word_hops",
            "schema",
            "transit_resident_words",
            "version",
        },
        context="retained S objective",
    )
    if objective["schema"] != "waferqeq.a2-objective" or objective["version"] != 1:
        _fail("retained S objective identity changed")
    for field in SCIENTIFIC_FIELDS:
        if objective[field] != measured[field]:
            _fail(
                f"retained objective {field} differs from independent schedule measure"
            )
    state_bytes = _canonical_json_bytes(
        {
            "batches": schedule["batches"],
            "schema": "waferqeq.a2-semantic-schedule-state",
            "trees": schedule["trees"],
            "version": 1,
        }
    )
    if (
        type(objective["canonical_state_hex"]) is not str
        or objective["canonical_state_hex"] != state_bytes.hex()
        or objective["canonical_state_sha256"] != _sha256_bytes(state_bytes)
    ):
        _fail("retained canonical state differs from the independent schedule bytes")
    return objective


def _build_proof_record(
    validated_envelope: Mapping[str, Any],
    *,
    ordinal: int,
    catalog: shard_validator.FrozenCellCatalog,
) -> dict[str, Any]:
    envelope = _require_exact_dict(
        validated_envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="validated S envelope",
    )
    record = envelope["record"]
    if (
        type(record) is not dict
        or envelope["record_sha256"] != _sha256_record(record)
        or envelope["record_sha256_scope"] != PROOF_SCOPE
    ):
        _fail("validated S envelope self-binding changed")
    expected_cell = catalog.expected_cell(shard_validator.DESIGN_S, ordinal)
    if (
        record.get("design_id") != shard_validator.DESIGN_S
        or record.get("plan_cell") != expected_cell
        or record.get("plan_cell_sha256")
        != catalog.cell_sha256s[shard_validator.DESIGN_S][ordinal]
    ):
        _fail("validated S envelope differs from the frozen catalog cell")
    outcome = record.get("outcome")
    if type(outcome) is not dict:
        _fail("validated S outcome is absent")
    cap_status = outcome.get("cap_status")
    if (
        outcome.get("status") != "completed"
        or outcome.get("all_stages_passed") is not True
        or outcome.get("failures") != []
        or type(cap_status) is not dict
        or cap_status.get("capped") is not False
        or cap_status.get("capped_reason") is not None
        or cap_status.get("solver_status") != "optimal"
    ):
        _fail("S analytical proof requires a completed, uncapped, all-stage outcome")
    schedule = outcome.get("schedule")
    measurements = _validate_schedule_and_measure(schedule, cell=expected_cell)
    if outcome.get("schedule_sha256") != measurements["schedule_sha256"]:
        _fail("retained S schedule digest differs from independent schedule bytes")
    objective = _validate_retained_objective(
        outcome.get("objective"),
        schedule=schedule,
        measured=measurements["measured"],
    )
    if outcome.get("objective_sha256") != _sha256_record(objective):
        _fail("retained S objective digest differs from independent objective bytes")
    target = {
        **measurements["lower_bounds"],
        **measurements["fixed_terms"],
    }
    if measurements["measured"] != target:
        differences = {
            field: {
                "attained": measurements["measured"][field],
                "required": target[field],
            }
            for field in SCIENTIFIC_FIELDS
            if measurements["measured"][field] != target[field]
        }
        _fail(
            "legal S schedule does not attain every analytical lower bound: "
            + json.dumps(differences, sort_keys=True, separators=(",", ":"))
        )
    closure = record.get("execution_source_closure")
    closure_sha256 = closure.get("closure_sha256") if type(closure) is dict else None
    _require_sha256(closure_sha256, context="S execution closure SHA-256")
    observed = {field: objective[field] for field in SCIENTIFIC_FIELDS}
    return {
        "abstract_profile_sha256": measurements["abstract_profile_sha256"],
        "analytical_edge_batch_lower_bounds": measurements["edge_batch_lower_bounds"],
        "analytical_lower_bounds": measurements["lower_bounds"],
        "checks": {
            "all_five_scientific_fields_attain_exact_bound": True,
            "canonical_state_binding_recomputed": True,
            "directed_edge_payload_bounds_recomputed": True,
            "fixed_tree_and_workload_bindings_recomputed": True,
            "payload_word_hops_and_transit_words_fixed": True,
            "root_terminal_depth_bound_recomputed": True,
            "schedule_legality_and_resources_recomputed": True,
            "validated_exact_frozen_S_cell_consumed": True,
        },
        "claim_boundary": CLAIM_BOUNDARY,
        "design_id": shard_validator.DESIGN_S,
        "execution_plan_sha256": record.get("execution_plan_sha256"),
        "execution_source_closure_sha256": closure_sha256,
        "fixed_objective_terms": measurements["fixed_terms"],
        "fixed_tree_sha256": measurements["fixed_tree_sha256"],
        "input_shard_record_sha256": envelope["record_sha256"],
        "observed_scientific_tuple": observed,
        "ordinal": ordinal,
        "plan_cell_sha256": record["plan_cell_sha256"],
        "proof_method": (
            "independent-fixed-tree-depth-edge-payload-and-fixed-term-"
            "analytical-lower-bounds-v1"
        ),
        "protocol_file_sha256": record.get("protocol_file_sha256"),
        "protocol_sha256": record.get("protocol_sha256"),
        "schedule_sha256": measurements["schedule_sha256"],
        "schema": PROOF_SCHEMA,
        "status": "fixed-tree-five-field-scientific-optimality-certified",
        "version": PROOF_VERSION,
        "workload_sha256": measurements["workload_sha256"],
    }


def proof_record_sha256(record: Mapping[str, Any]) -> str:
    """Return the deterministic canonical-JSON digest for one proof record."""

    return _sha256_record(record)


def _proof_envelope(record: Mapping[str, Any]) -> dict[str, Any]:
    body = dict(record)
    return {
        "record": body,
        "record_sha256": proof_record_sha256(body),
        "record_sha256_scope": PROOF_SCOPE,
    }


def certify_validated_restricted_envelope(
    envelope: object,
    *,
    ordinal: int,
    catalog: shard_validator.FrozenCellCatalog | None = None,
    expected_execution_source_closure: Mapping[str, Any] | str | None = None,
) -> dict[str, Any]:
    """Validate one S envelope, then return its analytical proof envelope."""

    if catalog is None:
        catalog = shard_validator.load_frozen_cell_catalog()
    try:
        validated = shard_validator.validate_shard_envelope(
            envelope,
            design_id=shard_validator.DESIGN_S,
            ordinal=ordinal,
            expected_execution_source_closure=expected_execution_source_closure,
            catalog=catalog,
        )
    except shard_validator.CausalShardValidationError as error:
        raise RestrictedFixedStateOptimalityError(str(error)) from error
    return _proof_envelope(
        _build_proof_record(validated, ordinal=ordinal, catalog=catalog)
    )


def certify_validated_s_envelope(
    envelope: object,
    *,
    ordinal: int,
    catalog: shard_validator.FrozenCellCatalog | None = None,
    expected_execution_source_closure: Mapping[str, Any] | str | None = None,
) -> dict[str, Any]:
    """Compatibility entry point named for the restricted design-S census."""

    return certify_validated_restricted_envelope(
        envelope,
        ordinal=ordinal,
        catalog=catalog,
        expected_execution_source_closure=expected_execution_source_closure,
    )


def certify_restricted_shard_bytes(
    raw: bytes,
    *,
    ordinal: int,
    catalog: shard_validator.FrozenCellCatalog | None = None,
    expected_execution_source_closure: Mapping[str, Any] | str | None = None,
) -> dict[str, Any]:
    """Validate canonical S shard bytes, then return their analytical proof."""

    if catalog is None:
        catalog = shard_validator.load_frozen_cell_catalog()
    try:
        validated = shard_validator.validate_shard_bytes(
            raw,
            design_id=shard_validator.DESIGN_S,
            ordinal=ordinal,
            expected_execution_source_closure=expected_execution_source_closure,
            catalog=catalog,
        )
    except shard_validator.CausalShardValidationError as error:
        raise RestrictedFixedStateOptimalityError(str(error)) from error
    return _proof_envelope(
        _build_proof_record(validated, ordinal=ordinal, catalog=catalog)
    )


__all__ = [
    "CLAIM_BOUNDARY",
    "PROOF_SCHEMA",
    "PROOF_SCOPE",
    "PROOF_VERSION",
    "RestrictedFixedStateOptimalityError",
    "certify_restricted_shard_bytes",
    "certify_validated_restricted_envelope",
    "certify_validated_s_envelope",
    "proof_record_sha256",
]
