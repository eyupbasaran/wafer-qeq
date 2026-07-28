"""Frozen-candidate generator for the future WaferQEq E1 blind cohort.

This module is deliberately independent of solver and scheduler code.  It
turns a future, externally validated NIST beacon pulse into deterministic
fixed-tree abstract cases and a whole-group validation/blind split.  It does
not fetch a beacon, run a solver, inspect an outcome, or write evidence.
"""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

from .ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
    abstract_profile_record,
    abstract_profile_sha256,
    workload_record,
    workload_sha256,
)
from .search_audit import fixed_tree_set_sha256


FREEZE_SCHEMA = "waferqeq.e1-blind-cohort-freeze"
FREEZE_VERSION = 1
CASE_SCHEMA = "waferqeq.e1-blind-fixed-tree-case"
COHORT_SCHEMA = "waferqeq.e1-blind-cohort-manifest"
BEACON_EVIDENCE_SCHEMA = "waferqeq.nist-beacon-selection-evidence"
TARGET_PULSE_TIME = "2026-08-10T00:00:00Z"
BEACON_DOMAIN = b"WaferQEq-E1-blind-v1|"
RNG_DOMAIN = b"WaferQEq-E1-hash-rng-v1|"
SOURCE_RELATIVE_PATH = "src/waferqeq_compiler/e1_blind_cohort.py"
REPO_ROOT = Path(__file__).resolve().parents[2]


class FreezeMismatch(ValueError):
    """Raised when a freeze artifact or generation input fails closed."""


def canonical_bytes(record: Any) -> bytes:
    """Return canonical, portable JSON bytes."""

    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def record_sha256(record: Any) -> str:
    return hashlib.sha256(canonical_bytes(record)).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _require_sha256(name: str, value: object) -> str:
    if not _is_sha256(value):
        raise FreezeMismatch(f"{name} must be a lowercase SHA-256 digest")
    assert isinstance(value, str)
    return value


def _parse_utc(value: object, name: str) -> datetime:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise FreezeMismatch(f"{name} must be a canonical UTC timestamp")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as error:
        raise FreezeMismatch(f"{name} is not a valid timestamp") from error
    if parsed.tzinfo != timezone.utc:
        raise FreezeMismatch(f"{name} must use UTC")
    return parsed


class HashRng:
    """Version-stable SHA-256 counter stream with unbiased ``randbelow``."""

    def __init__(self, seed: bytes, domain: str) -> None:
        if len(seed) != 32:
            raise ValueError("HashRng seed must contain 32 bytes")
        if not domain or not domain.isascii():
            raise ValueError("HashRng domain must be nonempty ASCII")
        self._key = hashlib.sha256(
            RNG_DOMAIN + seed.hex().encode("ascii") + b"|" + domain.encode("ascii")
        ).digest()
        self._counter = 0
        self._buffer = bytearray()

    def _refill(self) -> None:
        block = hashlib.sha256(
            RNG_DOMAIN + self._key + b"|" + self._counter.to_bytes(8, "big")
        ).digest()
        self._counter += 1
        self._buffer.extend(block)

    def bytes(self, count: int) -> bytes:
        if count < 0:
            raise ValueError("byte count must be nonnegative")
        while len(self._buffer) < count:
            self._refill()
        result = bytes(self._buffer[:count])
        del self._buffer[:count]
        return result

    def randbelow(self, stop: int) -> int:
        if not isinstance(stop, int) or isinstance(stop, bool) or stop <= 0:
            raise ValueError("randbelow stop must be a positive integer")
        byte_count = max(1, (stop.bit_length() + 7) // 8)
        sample_space = 1 << (8 * byte_count)
        acceptance_limit = sample_space - sample_space % stop
        while True:
            candidate = int.from_bytes(self.bytes(byte_count), "big")
            if candidate < acceptance_limit:
                return candidate % stop

    def shuffle(self, values: list[Any]) -> None:
        for index in range(len(values) - 1, 0, -1):
            other = self.randbelow(index + 1)
            values[index], values[other] = values[other], values[index]


def normalize_beacon_output(value: object) -> str:
    """Validate the exact 512-bit NIST pulse output representation."""

    if not isinstance(value, str) or len(value) != 128:
        raise FreezeMismatch("beacon output must contain 128 lowercase hex digits")
    if any(character not in "0123456789abcdef" for character in value):
        raise FreezeMismatch("beacon output must contain 128 lowercase hex digits")
    return value


def derive_root_seed(beacon_output: object) -> str:
    """Implement the preregistered beacon-to-seed formula exactly."""

    normalized = normalize_beacon_output(beacon_output)
    return hashlib.sha256(BEACON_DOMAIN + normalized.encode("ascii")).hexdigest()


def validate_beacon_evidence(record: object) -> dict[str, Any]:
    """Validate evidence supplied by a future, separate beacon retriever."""

    if not isinstance(record, dict):
        raise FreezeMismatch("beacon evidence must be an object")
    required = {
        "schema",
        "version",
        "source",
        "selection_target_utc",
        "pulse_timestamp_utc",
        "output_value",
        "chain_valid",
        "first_chain_valid_at_or_after_target",
        "raw_pulse_sha256",
        "chain_validation_report_sha256",
    }
    if set(record) != required:
        raise FreezeMismatch("beacon evidence fields differ from the freeze")
    if (
        record["schema"] != BEACON_EVIDENCE_SCHEMA
        or record["version"] != FREEZE_VERSION
        or record["source"] != "nist-randomness-beacon-2.0"
        or record["selection_target_utc"] != TARGET_PULSE_TIME
    ):
        raise FreezeMismatch("beacon evidence identity differs from the freeze")
    if record["chain_valid"] is not True:
        raise FreezeMismatch("beacon pulse is not chain-valid")
    if record["first_chain_valid_at_or_after_target"] is not True:
        raise FreezeMismatch("beacon selection firstness is not established")
    target = _parse_utc(TARGET_PULSE_TIME, "selection target")
    pulse = _parse_utc(record["pulse_timestamp_utc"], "pulse timestamp")
    if pulse < target:
        raise FreezeMismatch("beacon pulse predates the selection target")
    if (pulse - target).total_seconds() > 24 * 60 * 60:
        raise FreezeMismatch(
            "beacon pulse exceeds the 24-hour window; amendment required"
        )
    normalize_beacon_output(record["output_value"])
    _require_sha256("raw pulse digest", record["raw_pulse_sha256"])
    _require_sha256(
        "chain validation report digest",
        record["chain_validation_report_sha256"],
    )
    return dict(record)


def _source_closure_matches(spec: dict[str, Any]) -> None:
    closure = spec.get("source_closure")
    if not isinstance(closure, list) or not closure:
        raise FreezeMismatch("source closure must be a nonempty array")
    observed_paths: list[str] = []
    for entry in closure:
        if not isinstance(entry, dict) or set(entry) != {"path", "sha256"}:
            raise FreezeMismatch("source closure record is malformed")
        relative = entry["path"]
        if (
            not isinstance(relative, str)
            or not relative
            or Path(relative).is_absolute()
        ):
            raise FreezeMismatch("source closure paths must be repository-relative")
        expected = _require_sha256("source closure digest", entry["sha256"])
        path = REPO_ROOT / relative
        if not path.is_file() or file_sha256(path) != expected:
            raise FreezeMismatch(f"source closure mismatch for {relative}")
        observed_paths.append(relative)
    if observed_paths != sorted(set(observed_paths)):
        raise FreezeMismatch("source closure paths must be sorted and unique")
    if SOURCE_RELATIVE_PATH not in observed_paths:
        raise FreezeMismatch("source closure does not bind this generator")


def validate_freeze_spec(
    spec: object, *, check_source_closure: bool = True
) -> dict[str, Any]:
    """Validate non-shrinkable cohort, quota, and failure contracts."""

    if not isinstance(spec, dict):
        raise FreezeMismatch("freeze spec must be an object")
    if (
        spec.get("schema") != FREEZE_SCHEMA
        or spec.get("version") != FREEZE_VERSION
        or spec.get("status")
        != "freeze-candidate-uncommitted-and-not-externally-timestamped"
    ):
        raise FreezeMismatch("freeze identity or status differs")
    protected = spec.get("protected_preregistration")
    if not isinstance(protected, dict):
        raise FreezeMismatch("protected preregistration binding is absent")
    if protected.get("path") != "docs/paper/a12-e1-preregistration-v1.json":
        raise FreezeMismatch("protected preregistration path differs")
    _require_sha256("protected preregistration digest", protected.get("sha256"))

    cohort = spec.get("cohort")
    if not isinstance(cohort, dict):
        raise FreezeMismatch("cohort contract is absent")
    expected_counts = {
        "group_count": 24,
        "cases_per_group": 10,
        "case_count": 240,
        "validation_group_count": 8,
        "blind_group_count": 16,
        "intended_feasible_group_count": 12,
        "intended_infeasible_group_count": 12,
        "minimum_blind_intended_feasible_case_count": 40,
        "minimum_blind_exact_complete_case_count": 40,
    }
    for field, expected in expected_counts.items():
        if cohort.get(field) != expected:
            raise FreezeMismatch(f"cohort {field} differs from {expected}")
    if cohort.get("replacement_or_resampling_allowed") is not False:
        raise FreezeMismatch("replacement and resampling must be forbidden")
    if cohort.get("split_unit") != "whole-generator-group":
        raise FreezeMismatch("split unit must be the whole generator group")

    groups = spec.get("groups")
    if not isinstance(groups, list) or len(groups) != 24:
        raise FreezeMismatch("freeze must enumerate exactly 24 groups")
    expected_group_ids = [f"g{index:02d}" for index in range(24)]
    if [group.get("group_id") for group in groups if isinstance(group, dict)] != (
        expected_group_ids
    ):
        raise FreezeMismatch("group IDs must be contiguous g00..g23")
    fields = {
        "group_id",
        "mesh",
        "fanout",
        "congestion",
        "payload",
        "resource_capacity",
        "intended_feasibility",
        "infeasibility_mechanism",
    }
    for group in groups:
        if not isinstance(group, dict) or set(group) != fields:
            raise FreezeMismatch("group template fields differ from the freeze")

    required_quotas = {
        "mesh": {"2x2": 6, "3x2": 6, "3x3": 6, "4x3": 6},
        "fanout": {"1": 8, "2": 8, "3+": 8},
        "congestion": {"low": 8, "medium": 8, "high": 8},
        "payload": {"unit": 8, "bimodal": 8, "heterogeneous": 8},
        "resource_capacity": {"symmetric": 12, "asymmetric": 12},
        "intended_feasibility": {"feasible": 12, "infeasible": 12},
    }
    declared_quotas = spec.get("global_group_quotas")
    if declared_quotas != required_quotas:
        raise FreezeMismatch("declared global quotas differ from the freeze")
    for field, expected in required_quotas.items():
        observed = Counter(group[field] for group in groups)
        if dict(sorted(observed.items())) != dict(sorted(expected.items())):
            raise FreezeMismatch(f"realized {field} quotas differ")

    infeasible = [g for g in groups if g["intended_feasibility"] == "infeasible"]
    infeasible_half_quotas = {
        field: {level: count // 2 for level, count in quota.items()}
        for field, quota in required_quotas.items()
        if field != "intended_feasibility"
    }
    for field, expected in infeasible_half_quotas.items():
        if dict(sorted(Counter(group[field] for group in infeasible).items())) != (
            dict(sorted(expected.items()))
        ):
            raise FreezeMismatch(
                f"infeasible groups do not exactly halve {field} strata"
            )
    if any(
        group["infeasibility_mechanism"]
        not in {
            "none",
            "payload-exceeds-batch-capacity",
            "mandatory-terminal-residency-overflow",
        }
        for group in groups
    ):
        raise FreezeMismatch("unsupported infeasibility mechanism")
    if any(
        (group["intended_feasibility"] == "feasible")
        != (group["infeasibility_mechanism"] == "none")
        for group in groups
    ):
        raise FreezeMismatch("feasibility label and mechanism disagree")

    generator = spec.get("generator")
    if not isinstance(generator, dict):
        raise FreezeMismatch("generator contract is absent")
    if generator.get("randomness") != (
        "sha256-counter-stream-with-rejection-randbelow-v1"
    ):
        raise FreezeMismatch("randomness algorithm differs")
    if generator.get("case_variants") != list(range(10)):
        raise FreezeMismatch("case variants must be exactly 0..9")
    if generator.get("maximum_topology_attempts") != 4096:
        raise FreezeMismatch("topology attempt cap differs")
    if (
        spec.get("analysis_denominator_policy", {}).get("failure_to_reach_minimum")
        != "fail-the-cohort-with-no-replacement-resampling-or-seed-change"
    ):
        raise FreezeMismatch("minimum denominator failure policy differs")
    if check_source_closure:
        _source_closure_matches(spec)
    return spec


def load_freeze_spec(path: Path) -> tuple[dict[str, Any], str]:
    payload = path.read_bytes()
    try:
        decoded = payload.decode("ascii")
        spec = json.loads(decoded)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise FreezeMismatch("freeze spec must be valid ASCII JSON") from error
    validate_freeze_spec(spec)
    return spec, hashlib.sha256(payload).hexdigest()


def _root_seed_bytes(root_seed_sha256: object) -> bytes:
    return bytes.fromhex(_require_sha256("root seed", root_seed_sha256))


def _derive_seed(root_seed: bytes, domain: str) -> bytes:
    if not domain or not domain.isascii():
        raise ValueError("seed domain must be nonempty ASCII")
    return hashlib.sha256(
        RNG_DOMAIN
        + root_seed.hex().encode("ascii")
        + b"|derive|"
        + domain.encode("ascii")
    ).digest()


def fisher_yates_group_ids(root_seed_sha256: object) -> tuple[str, ...]:
    """Return the frozen whole-group split permutation."""

    root = _root_seed_bytes(root_seed_sha256)
    groups = [f"g{index:02d}" for index in range(24)]
    HashRng(_derive_seed(root, "group-split"), "fisher-yates").shuffle(groups)
    return tuple(groups)


def _directed_edges(mesh: MeshSpec) -> list[tuple[int, int]]:
    edges: list[tuple[int, int]] = []
    for sender in range(mesh.pe_count):
        for receiver in range(mesh.pe_count):
            if mesh.is_adjacent(sender, receiver):
                edges.append((sender, receiver))
    return edges


def _neighbors(mesh: MeshSpec, pe: int) -> list[int]:
    x, y = mesh.coordinates(pe)
    result: list[int] = []
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        other_x, other_y = x + dx, y + dy
        if 0 <= other_x < mesh.width and 0 <= other_y < mesh.height:
            result.append(mesh.rank(other_x, other_y))
    return result


def _tree_with_forced_trunk(
    mesh: MeshSpec,
    value_id: int,
    trunk: tuple[int, int],
    remote_terminal_count: int,
    rng: HashRng,
) -> MulticastTree:
    source, receiver = trunk
    parents: dict[int, int] = {source: source, receiver: source}
    queue: deque[int] = deque((receiver, source))
    while queue:
        pe = queue.popleft()
        candidates = _neighbors(mesh, pe)
        rng.shuffle(candidates)
        for candidate in candidates:
            if candidate not in parents:
                parents[candidate] = pe
                queue.append(candidate)
    if len(parents) != mesh.pe_count:
        raise AssertionError("rectangular mesh BFS did not reach every PE")

    terminal_candidates = [
        pe for pe in range(mesh.pe_count) if pe not in {source, receiver}
    ]
    rng.shuffle(terminal_candidates)
    selected = [receiver]
    selected.extend(terminal_candidates[: remote_terminal_count - 1])
    terminals = tuple(sorted((source, *selected)))

    edges: set[tuple[int, int]] = set()
    for terminal in selected:
        current = terminal
        while current != source:
            parent = parents[current]
            edges.add((parent, current))
            current = parent
    return MulticastTree(
        value_id=value_id,
        root_pe=source,
        terminal_pes=terminals,
        edges=tuple(sorted(edges)),
    )


def _peak_directed_tree_load(trees: tuple[MulticastTree, ...]) -> int:
    load = Counter(edge for tree in trees for edge in tree.edges)
    return max(load.values(), default=0)


def _topology(
    case_seed: bytes,
    group: dict[str, Any],
    variant: int,
    maximum_attempts: int,
) -> tuple[MeshSpec, tuple[MulticastTree, ...], int, int]:
    width, height = (int(part) for part in group["mesh"].split("x"))
    mesh = MeshSpec(width, height)
    value_count = {"low": 3, "medium": 4, "high": 5}[group["congestion"]]
    remote_count = {"1": 1, "2": 2, "3+": 3}[group["fanout"]]
    edges = _directed_edges(mesh)
    case_domain = f"{group['group_id']}-c{variant:02d}"

    for attempt in range(maximum_attempts):
        rng = HashRng(
            _derive_seed(case_seed, f"topology|{attempt}"),
            "topology",
        )
        shuffled_edges = list(edges)
        rng.shuffle(shuffled_edges)
        if group["congestion"] == "low":
            trunks = shuffled_edges[:value_count]
        elif group["congestion"] == "medium":
            common = shuffled_edges[0]
            distinct = [edge for edge in shuffled_edges[1:] if edge != common]
            trunks = [common, common, common, distinct[0]]
        else:
            trunks = [shuffled_edges[0]] * value_count
        trees = tuple(
            _tree_with_forced_trunk(mesh, value_id, trunk, remote_count, rng)
            for value_id, trunk in enumerate(trunks)
        )
        peak = _peak_directed_tree_load(trees)
        accepted = (
            (group["congestion"] == "low" and peak <= 2)
            or (group["congestion"] == "medium" and 3 <= peak <= 4)
            or (group["congestion"] == "high" and peak == 5)
        )
        if accepted:
            return mesh, trees, peak, attempt + 1
    raise FreezeMismatch(f"{case_domain} exhausted the frozen topology attempt cap")


def _payloads(
    case_seed: bytes,
    group: dict[str, Any],
    variant: int,
    value_count: int,
) -> tuple[int, ...]:
    base = {
        "unit": [1],
        "bimodal": [1, 4],
        "heterogeneous": [1, 2, 3, 5],
    }[group["payload"]]
    rng = HashRng(
        _derive_seed(
            case_seed,
            "payload",
        ),
        "payload",
    )
    offset = rng.randbelow(len(base))
    return tuple(base[(offset + index) % len(base)] for index in range(value_count))


def _tree_record(tree: MulticastTree) -> dict[str, Any]:
    return {
        "value_id": tree.value_id,
        "root_pe": tree.root_pe,
        "terminal_pes": list(tree.terminal_pes),
        "edges": [list(edge) for edge in tree.edges],
    }


def _group_by_id(spec: dict[str, Any], group_id: str) -> dict[str, Any]:
    for group in spec["groups"]:
        if group["group_id"] == group_id:
            return group
    raise FreezeMismatch(f"unknown group ID {group_id}")


def generate_case_record(
    root_seed_sha256: object,
    spec: object,
    freeze_spec_sha256: object,
    group_id: str,
    variant: int,
) -> dict[str, Any]:
    """Generate one input-only fixed-tree case from frozen factors."""

    validated = validate_freeze_spec(spec, check_source_closure=False)
    spec_digest = _require_sha256("freeze spec digest", freeze_spec_sha256)
    if (
        not isinstance(variant, int)
        or isinstance(variant, bool)
        or not 0 <= variant < 10
    ):
        raise FreezeMismatch("case variant must be an integer in 0..9")
    root = _root_seed_bytes(root_seed_sha256)
    group = _group_by_id(validated, group_id)
    case_id = f"{group_id}-c{variant:02d}"
    group_seed = _derive_seed(root, f"group|{group_id}")
    case_seed = _derive_seed(group_seed, f"case|{variant}")
    mesh, topology_trees, peak_load, attempt_count = _topology(
        case_seed,
        group,
        variant,
        validated["generator"]["maximum_topology_attempts"],
    )
    payloads = _payloads(case_seed, group, variant, len(topology_trees))
    demands = tuple(
        ValueDemand(
            value_id=tree.value_id,
            source_pe=tree.root_pe,
            terminal_pes=tree.terminal_pes,
            payload_words=payloads[tree.value_id],
        )
        for tree in topology_trees
    )
    workload = WorkloadIR(
        mesh=mesh,
        demands=demands,
        label=f"waferqeq-e1-blind-v1:{case_id}",
        provenance=(
            ("case_id", case_id),
            ("case_seed_sha256", case_seed.hex()),
            ("freeze_spec_sha256", spec_digest),
            ("generator", "waferqeq-e1-blind-v1"),
            ("group_id", group_id),
        ),
    )
    mandatory = [0] * mesh.pe_count
    for demand in demands:
        for terminal in demand.terminal_pes:
            mandatory[terminal] += demand.payload_words
    mandatory_max = max(mandatory)
    total_payload = sum(payloads)
    batch_words = 6
    resident_words = total_payload
    mechanism = group["infeasibility_mechanism"]
    if mechanism == "payload-exceeds-batch-capacity":
        batch_words = max(payloads) - 1
        if batch_words <= 0:
            raise FreezeMismatch("payload infeasibility requires a nonunit payload")
    elif mechanism == "mandatory-terminal-residency-overflow":
        resident_words = mandatory_max - 1
        if resident_words <= 0:
            raise FreezeMismatch("residency infeasibility requires mandatory load > 1")

    if group["resource_capacity"] == "symmetric":
        outgoing = incoming = 1
        capacities = (("receiver:recv0", 1), ("sender:send0", 1))
        asymmetry_direction = "none"
    elif variant % 2 == 0:
        outgoing, incoming = 2, 1
        capacities = (
            ("receiver:recv0", 1),
            ("sender:send0", 1),
            ("sender:send1", 1),
        )
        asymmetry_direction = "send-heavy"
    else:
        outgoing, incoming = 1, 2
        capacities = (
            ("receiver:recv0", 1),
            ("receiver:recv1", 1),
            ("sender:send0", 1),
        )
        asymmetry_direction = "receive-heavy"
    profile = AbstractProfile(
        profile_id=f"waferqeq-e1-blind-v1:{case_id}",
        slots_per_epoch=1 + variant % 2,
        max_batch_words=batch_words,
        max_outgoing_batches_per_pe_slot=outgoing,
        max_incoming_batches_per_pe_slot=incoming,
        max_resident_words_per_pe=resident_words,
        resource_capacities=capacities,
    )
    trees = tuple(topology_trees)
    if mechanism == "none":
        construction_check = {
            "kind": "constructive-serial-feasibility-v1",
            "all_payloads_fit_one_batch": max(payloads) <= batch_words,
            "resident_capacity_covers_all_values": resident_words >= total_payload,
            "every_tree_edge_is_mesh_adjacent": all(
                mesh.is_adjacent(*edge) for tree in trees for edge in tree.edges
            ),
            "positive_sender_and_receiver_capacity": outgoing > 0 and incoming > 0,
        }
        if set(construction_check.values()) != {
            "constructive-serial-feasibility-v1",
            True,
        }:
            raise AssertionError("constructive feasible case invariant failed")
    elif mechanism == "payload-exceeds-batch-capacity":
        construction_check = {
            "kind": "direct-infeasibility-witness-v1",
            "mechanism": mechanism,
            "maximum_payload_words": max(payloads),
            "max_batch_words": batch_words,
            "strict_violation": max(payloads) > batch_words,
        }
    else:
        construction_check = {
            "kind": "direct-infeasibility-witness-v1",
            "mechanism": mechanism,
            "maximum_mandatory_terminal_words": mandatory_max,
            "max_resident_words_per_pe": resident_words,
            "strict_violation": mandatory_max > resident_words,
        }
    return {
        "schema": CASE_SCHEMA,
        "version": FREEZE_VERSION,
        "kind": "input-only-fixed-tree-case",
        "case_id": case_id,
        "group_id": group_id,
        "variant": variant,
        "freeze_spec_sha256": spec_digest,
        "case_seed_sha256": case_seed.hex(),
        "strata": {
            "mesh": group["mesh"],
            "fanout": group["fanout"],
            "congestion": group["congestion"],
            "payload": group["payload"],
            "resource_capacity": group["resource_capacity"],
            "intended_feasibility": group["intended_feasibility"],
        },
        "generation_diagnostics": {
            "topology_attempt_count": attempt_count,
            "directed_tree_edge_peak_load": peak_load,
            "resource_asymmetry_direction": asymmetry_direction,
        },
        "construction_check": construction_check,
        "workload": workload_record(workload),
        "workload_sha256": workload_sha256(workload),
        "fixed_trees": [_tree_record(tree) for tree in trees],
        "fixed_tree_set_sha256": fixed_tree_set_sha256(workload, trees),
        "abstract_profile": abstract_profile_record(profile),
        "abstract_profile_sha256": abstract_profile_sha256(profile),
    }


@dataclass(frozen=True, slots=True)
class FreezeAttestation:
    """Commit and external timestamp required before authoritative generation."""

    commit_sha: str
    external_timestamp_receipt_sha256: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.commit_sha, str)
            or len(self.commit_sha) not in {40, 64}
            or any(character not in "0123456789abcdef" for character in self.commit_sha)
        ):
            raise FreezeMismatch("freeze commit must be a lowercase 40/64-hex ID")
        _require_sha256(
            "external timestamp receipt",
            self.external_timestamp_receipt_sha256,
        )


@dataclass(frozen=True, slots=True)
class CohortBundle:
    """Pure in-memory content-addressed cohort bundle."""

    manifest: dict[str, Any]
    cases: tuple[dict[str, Any], ...]

    def output_bytes(self) -> dict[str, bytes]:
        outputs: dict[str, bytes] = {}
        for case in self.cases:
            digest = record_sha256(case)
            path = f"cases/{case['case_id']}.{digest}.json"
            outputs[path] = canonical_bytes(case) + b"\n"
        manifest_digest = record_sha256(self.manifest)
        outputs[f"manifest.{manifest_digest}.json"] = (
            canonical_bytes(self.manifest) + b"\n"
        )
        return outputs


def _build_bundle(
    root_seed_sha256: str,
    spec: dict[str, Any],
    freeze_spec_sha256: str,
    *,
    generation_status: str,
    beacon_evidence: dict[str, Any] | None,
    attestation: FreezeAttestation | None,
) -> CohortBundle:
    permutation = fisher_yates_group_ids(root_seed_sha256)
    validation_groups = permutation[:8]
    blind_groups = permutation[8:]
    cases = tuple(
        generate_case_record(
            root_seed_sha256,
            spec,
            freeze_spec_sha256,
            group["group_id"],
            variant,
        )
        for group in spec["groups"]
        for variant in range(10)
    )
    case_hashes = {case["case_id"]: record_sha256(case) for case in cases}
    group_hashes = {
        group_id: record_sha256(
            {
                "group_id": group_id,
                "case_sha256": [
                    case_hashes[f"{group_id}-c{variant:02d}"] for variant in range(10)
                ],
            }
        )
        for group_id in (f"g{index:02d}" for index in range(24))
    }
    blind_feasible = sum(
        10
        for group_id in blind_groups
        if _group_by_id(spec, group_id)["intended_feasibility"] == "feasible"
    )
    if blind_feasible < 40:
        raise AssertionError("whole-group split violated the frozen denominator floor")
    manifest = {
        "schema": COHORT_SCHEMA,
        "version": FREEZE_VERSION,
        "status": generation_status,
        "freeze_spec_sha256": freeze_spec_sha256,
        "protected_preregistration_sha256": spec["protected_preregistration"]["sha256"],
        "freeze_attestation": (
            None
            if attestation is None
            else {
                "commit_sha": attestation.commit_sha,
                "external_timestamp_receipt_sha256": (
                    attestation.external_timestamp_receipt_sha256
                ),
            }
        ),
        "beacon_evidence": beacon_evidence,
        "root_seed_sha256": root_seed_sha256,
        "group_permutation": list(permutation),
        "validation_groups": list(validation_groups),
        "blind_groups": list(blind_groups),
        "case_count": len(cases),
        "group_count": 24,
        "cases_per_group": 10,
        "blind_intended_feasible_case_count": blind_feasible,
        "case_sha256": case_hashes,
        "group_sha256": group_hashes,
        "cohort_content_sha256": record_sha256(
            {"case_sha256": case_hashes, "group_sha256": group_hashes}
        ),
    }
    return CohortBundle(manifest=manifest, cases=cases)


def build_test_vector_bundle(
    root_seed_sha256: object,
    spec: object,
    freeze_spec_sha256: object,
) -> CohortBundle:
    """Build a visibly non-authoritative bundle for deterministic tests only."""

    validated = validate_freeze_spec(spec, check_source_closure=False)
    root = _require_sha256("root seed", root_seed_sha256)
    spec_digest = _require_sha256("freeze spec digest", freeze_spec_sha256)
    return _build_bundle(
        root,
        validated,
        spec_digest,
        generation_status="synthetic-test-vector-only-not-cohort-evidence",
        beacon_evidence=None,
        attestation=None,
    )


def build_authoritative_cohort_bundle(
    beacon_evidence: object,
    attestation: FreezeAttestation,
    freeze_spec_path: Path,
) -> CohortBundle:
    """Build future inputs only after validating beacon and freeze evidence."""

    if not isinstance(attestation, FreezeAttestation):
        raise FreezeMismatch("authoritative generation requires freeze attestation")
    if not isinstance(freeze_spec_path, Path):
        raise FreezeMismatch("authoritative generation requires a spec Path")
    validated, spec_digest = load_freeze_spec(freeze_spec_path)
    evidence = validate_beacon_evidence(beacon_evidence)
    root = derive_root_seed(evidence["output_value"])
    return _build_bundle(
        root,
        validated,
        spec_digest,
        generation_status="authoritative-input-bundle-generated-after-freeze",
        beacon_evidence=evidence,
        attestation=attestation,
    )
