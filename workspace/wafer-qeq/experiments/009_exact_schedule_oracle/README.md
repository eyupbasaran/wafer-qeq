# Experiment 009: exact abstract schedule oracle

Status: host-side formal checkpoint; physical WSE legality and performance are
not claimed.

This experiment independently enumerates the finite monotone-residency state
space for tiny irregular multicast workloads. For a completed search it either
returns a verifier-accepted schedule with the globally minimum number of
abstract causal epochs, or proves that no schedule exists under the supplied
abstract profile. The supported correctness domain is at most eight PEs and
eight values; this is not a promise that every instance in that domain will
finish within practical resource limits.

The fixed-placement search enumerates adjacent first deliveries, multi-value
packing, slots, sender and receiver resources, persistent resident words, and
strict epoch-barrier causality. A separate wrapper enumerates every injective
logical-vertex placement and invokes the fixed-placement search, so its result
is globally optimal over placement as well as route, packing, slot, and epoch
within the v1 model. Explicit state, action, or placement caps abort with
`OracleSearchLimit` and produce no optimality or infeasibility claim.

Every successful witness is reconstructed as canonical `ScheduleIR`, replayed
through the independent verifier, and summarized with content-addressed
workload, profile, frontier, schedule, and result hashes. Focused tests cover
causality, deterministic route choice, multicast branching, packing, slot and
named-resource reuse, memory and payload infeasibility, bound soundness,
search-cap failure, hash-seed independence, exhaustive placement, and global
placement infeasibility.

An independently encoded SciPy/HiGHS time-expanded MILP now optimizes the same
epoch objective for fixed trees. It requires a verifier-accepted incumbent,
requests zero MIP gap, replays every rounded solver row with exact integer
arithmetic, and replays the decoded result through the verifier. Ten shared
tiny cases currently match the exhaustive oracle exactly. HiGHS optimality is
a numerical branch-and-bound result, not a machine-checkable formal proof.

A separate fixed-batch precedence certificate reconstructs the batch DAG and
its canonical longest causal path. On frozen M4, fixed-tree dilation is 19 but
the current packed batches contain a replayable 20-batch chain. This proves
only that those exact groupings cannot be rescheduled into 19 epochs; a
different repacking may still do so.

## Frozen M4 repacking result

The repacking question is now resolved for the abstract fixed-tree model. The
bounded runner `run_m4_fixed_tree_19.py` rebuilt the frozen workload and trees,
verified the 20-epoch incumbent, and solved the independently encoded H=19
time-expanded model with SciPy 1.17.1 and HiGHS 1.12.0. HiGHS returned primal
19, dual 19, zero gap, and status optimal after one branch-and-bound node. The
rounded 160,541-variable witness passed all 306,373 intended integer rows with
exact integer arithmetic and the emitted schedule independently passed
`verify_schedule`.

The resulting fixed-tree schedule has:

- 19 abstract causal epochs and 38 used epoch/slot steps;
- 1,406 batches rather than the incumbent 2,017, a 30.3% reduction;
- the same 6,288 value-edge events, workload, placement, and trees;
- maximum packed batch size 30 words and maximum resident payload 196 words;
- model SHA-256
  `fcdcd3d8dbe371dd072ffed3409612e3303117b39634b19deb2aca9e4f685251`;
- witness SHA-256
  `ba363cb1e8c95ad4c47e9c5cd7d3ecb7dfced01b31b39a11905b2d10483ef9b1`;
  and
- verifier-replayed schedule SHA-256
  `3a65dc903ec2aad0ee812753bf85d8033fdc3512d5c68af614ed65892f01ca2d`.

Mean packing density increased from 3.12 to 4.47 value-edge events per batch
(43.5%), while singleton batches fell from 1,507 to 528. These are abstract
schedule-structure diagnostics, not measured CSL launch counts or cycle gains.

The independent abstract-profile lower bound is also 19, and the new fixed
batch precedence path has length 19. Therefore 19 is the numerical-MILP
optimum for this fixed workload, placement, tree set, and abstract profile;
the earlier 20 epochs were a packing/scheduling artifact. The solver used a
300-second limit, 50,000-node cap, 4 GiB RSS watchdog, and 345-second
controller cutoff; it completed in about 20 solver seconds with about 1.20 GB
peak worker RSS. Canonical preflight, model audit, solver log, schedule, result,
controller, and manifest artifacts are retained under
`evidence/m4-fixed-tree-19/`.

An unrelated CPU-heavy pytest process was active on the same workstation
during the bounded attempt. Its PID and observed RSS are retained in the
controller record. Consequently the elapsed times above are diagnostic run
metadata only and must not be used as clean solver-performance or application-
performance measurements; the feasibility, hashes, integer replay, zero-gap
objective, and verifier replay do not depend on that timing interpretation.

This does not show that the new packing lowers to the existing frozen M4 CSL
arrays or is executable on WSE-3. It remains an abstract compiler result until
IR v2 resource/storage legality and a generic compact terminal-deposition
engine are implemented and physically calibrated.

The claim boundary is intentionally narrow. The oracle optimizes abstract
causal epoch count. It does not prove CSL compilation, colors, router entries,
queues, DSRs, tasks, buffers, descriptor bytes, deposition slots, storage
liveness, simulator cycles, or WSE-3 speedup.

The first three validation steps above are now complete in
`experiments/010_cmps_exact_corpus`: 65 frozen cases include 50 completed
feasible oracle/MILP comparisons with zero mismatches, 11 completed exhaustive
infeasibility results, four explicit cap-aborts, bound checks, deterministic
replay, and fail-closed implementation/runtime provenance.

Next validation steps are:

1. keep corpus 010 immutable and extend only through a separately versioned
   chemistry-derived plus adversarial cohort manifest;
2. implement the scalable compiler and equal-budget prior-style controls from
   `docs/paper/CMPS_EVALUATION_PROTOCOL_DRAFT.md`;
3. measure median, p95, and worst exact gaps without dropping failures; and
4. establish IR-v2, CSL compile, and functional simulator correspondence
   before translating abstract epoch gains into any device claim.
