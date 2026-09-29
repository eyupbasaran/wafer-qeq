from __future__ import annotations

from dataclasses import dataclass
import hashlib
import itertools
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "wafer-qeq"
sys.path.insert(0, str(ROOT / "src"))

from waferqeq_compiler.a2_activation import A2Authorization
from waferqeq_compiler.a2_joint_optimizer import (
    A2JointDevelopmentOptions,
    generate_development_tree_candidates,
    open_development_optimizer_scope,
    optimize_development_joint_tree_pack_epoch,
)
from waferqeq_compiler.a2_objective import evaluate_a2_objective
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
)
from waferqeq_compiler.lexicographic_fixed_tree import (
    FixedTreeExhaustiveOptions,
    solve_fixed_tree_lexicographic_exhaustive,
)


def digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def profile(cap: int) -> AbstractProfile:
    return AbstractProfile(
        profile_id=f"strict-qeq-pair-cap-{cap}",
        slots_per_epoch=1,
        max_batch_words=cap,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=8,
        resource_capacities=(("receiver:recv0", 1), ("sender:send0", 1)),
    )


def path(mesh: MeshSpec, source: int, terminal: int, xy: bool) -> tuple[int, ...]:
    x, y = mesh.coordinates(source)
    tx, ty = mesh.coordinates(terminal)
    out = [source]

    def mx() -> None:
        nonlocal x
        while x != tx:
            x += 1 if tx > x else -1
            out.append(mesh.rank(x, y))

    def my() -> None:
        nonlocal y
        while y != ty:
            y += 1 if ty > y else -1
            out.append(mesh.rank(x, y))

    if xy:
        mx()
        my()
    else:
        my()
        mx()
    return tuple(out)


def tree(
    value_id: int,
    source: int,
    terminal: int,
    nodes: tuple[int, ...],
) -> MulticastTree:
    return MulticastTree(
        value_id=value_id,
        root_pe=source,
        terminal_pes=tuple(sorted((source, terminal))),
        edges=tuple(sorted(zip(nodes, nodes[1:]))),
    )


OPTIONS = FixedTreeExhaustiveOptions(
    max_events=16,
    max_layer_states=250_000,
    max_epoch_action_combinations=2_000_000,
    max_slot_subsets_per_state=1_000_000,
)


def solve(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, MulticastTree],
    p: AbstractProfile,
) -> tuple[tuple[int, int, int, int, int], ScheduleIR]:
    result = solve_fixed_tree_lexicographic_exhaustive(
        workload, trees, p, options=OPTIONS
    )
    if result.status != "optimal":
        raise RuntimeError((result.status, result.capped_reason))
    assert result.schedule is not None
    return evaluate_a2_objective(result.schedule, profile=p).objective.scientific_tuple, result.schedule


@dataclass(frozen=True)
class Hit:
    width: int
    height: int
    sources: tuple[int, int]
    terminal: int
    orientations: tuple[str, str]
    paths: tuple[tuple[int, ...], ...]
    cap2: tuple[tuple[int, int, int, int, int], ...]
    cap1: tuple[tuple[int, int, int, int, int], ...]
    cap1_all_equal: bool


def one_grid(width: int, height: int, max_hits: int = 20) -> list[Hit]:
    mesh = MeshSpec(width, height)
    p2 = profile(2)
    p1 = profile(1)
    hits: list[Hit] = []
    checked = 0
    for terminal in range(mesh.pe_count):
        others = [pe for pe in range(mesh.pe_count) if pe != terminal]
        for source0, source1 in itertools.permutations(others, 2):
            paths0 = (path(mesh, source0, terminal, True), path(mesh, source0, terminal, False))
            paths1 = (path(mesh, source1, terminal, True), path(mesh, source1, terminal, False))
            if paths0[0] == paths0[1] or paths1[0] == paths1[1]:
                continue
            workload = WorkloadIR(
                mesh=mesh,
                demands=(
                    ValueDemand(0, source0, tuple(sorted((source0, terminal))), 1),
                    ValueDemand(1, source1, tuple(sorted((source1, terminal))), 1),
                ),
                label="strict-qeq-pair-search",
                provenance=(("cohort", "development"),),
            )
            for i0, i1 in itertools.product((0, 1), repeat=2):
                # 0 means incumbent XY / alternative YX; 1 means the reverse.
                I0, A0 = paths0[i0], paths0[1 - i0]
                I1, A1 = paths1[i1], paths1[1 - i1]
                state_nodes = ((I0, I1), (A0, I1), (I0, A1), (A0, A1))
                state_trees = tuple(
                    (
                        tree(0, source0, terminal, pair[0]),
                        tree(1, source1, terminal, pair[1]),
                    )
                    for pair in state_nodes
                )
                cap2 = tuple(solve(workload, pair, p2)[0] for pair in state_trees)
                checked += 1
                II, AI, IA, AA = cap2
                if not (AI > II and IA > II and AA < II):
                    continue
                if len({item[3:] for item in cap2}) != 1:
                    continue
                cap1 = tuple(solve(workload, pair, p1)[0] for pair in state_trees)
                hits.append(
                    Hit(
                        width=width,
                        height=height,
                        sources=(source0, source1),
                        terminal=terminal,
                        orientations=("YX" if i0 else "XY", "YX" if i1 else "XY"),
                        paths=(I0, A0, I1, A1),
                        cap2=cap2,
                        cap1=cap1,
                        cap1_all_equal=len(set(cap1)) == 1,
                    )
                )
                print("HIT", hits[-1], flush=True)
                if len(hits) >= max_hits:
                    print("checked", checked, flush=True)
                    return hits
    print("grid", width, height, "checked", checked, "hits", len(hits), flush=True)
    return hits


def optimizer_audit(hit: Hit) -> None:
    mesh = MeshSpec(hit.width, hit.height)
    s0, s1 = hit.sources
    t = hit.terminal
    workload = WorkloadIR(
        mesh=mesh,
        demands=(
            ValueDemand(0, s0, tuple(sorted((s0, t))), 1),
            ValueDemand(1, s1, tuple(sorted((s1, t))), 1),
        ),
        label="strict-qeq-pair-search",
        provenance=(("cohort", "development"),),
    )
    trees = (
        tree(0, s0, t, hit.paths[0]),
        tree(1, s1, t, hit.paths[2]),
    )
    for cap in (2, 1):
        p = profile(cap)
        _, initial = solve(workload, trees, p)
        authorization = A2Authorization(
            cohort="development",
            protocol_sha256=digest("strict-qeq-pair-search"),
            activation_closure_sha256=None,
        )
        scope = open_development_optimizer_scope(workload, p, authorization)
        families = tuple(
            tuple(
                (candidate.family, candidate.tree.edges)
                for candidate in generate_development_tree_candidates(
                    initial, value_id=value_id, development_scope=scope
                )
            )
            for value_id in range(2)
        )
        print("CAP", cap, "FAMILIES", families)
        for width in (1, 2):
            result = optimize_development_joint_tree_pack_epoch(
                initial,
                profile=p,
                development_scope=scope,
                options=A2JointDevelopmentOptions(
                    max_values_per_move=width,
                    max_candidate_solves=128,
                    exhaustive_options=OPTIONS,
                ),
            )
            accepted = tuple(
                (
                    result.trials[step.accepted_attempt_index].phase,
                    result.trials[step.accepted_attempt_index].families,
                    step.before_objective.scientific_tuple,
                    step.after_objective.scientific_tuple,
                )
                for step in result.descent_steps
            )
            print(
                "CAP",
                cap,
                "WIDTH",
                width,
                "INITIAL",
                result.initial_objective.scientific_tuple,
                "FINAL",
                result.final_objective.scientific_tuple,
                "TREES",
                tuple(tree.edges for tree in result.final_schedule.trees),
                "ACCEPTED",
                accepted,
            )


def main() -> None:
    all_hits: list[Hit] = []
    for dims in ((3, 3), (4, 3), (3, 4), (4, 4), (5, 3), (3, 5)):
        hits = one_grid(*dims)
        all_hits.extend(hits)
        strict = [hit for hit in hits if hit.cap1_all_equal]
        if strict:
            print("STRICT-CAP1-EQUAL", strict[0])
            optimizer_audit(strict[0])
            return
        if hits:
            optimizer_audit(hits[0])
            return
    print("NO HITS")


if __name__ == "__main__":
    main()
