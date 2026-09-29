# M3 Gate D preregistration: planar dual-RHS transfer batching

## Status and purpose

This document freezes Gate D before any retained Gate D timing result is
inspected.  It defines a schedule-granularity ablation following the negative
Gate C result.  Gate C found that replacing all 43 `gather_p` ADD-allreduces
with the accepted exact 2-D exchange reduced modeled complete-solve payload
traffic by 71.055993% but increased the matched full-solve envelope by 41,194
cycles.  The 43 nested gathers accounted for 40,721 cycles, or 98.851775% of
that difference, and every gather had the same 947-cycle exact-minus-control
penalty.

Gate D asks a narrower causal question:

> At fixed numerical representation, payload address order, wire word order,
> physical routes, dependency depth, and source-counted payload word-hops,
> does combining each direction's two 15-word RHS DSD transfers into one
> 30-word DSD transfer reduce implemented exchange and complete-solve Fabric Simulator
> cycles?

This is an ABI and analysis preregistration, not a performance result.  Gate C
source files, captures, result records, and hashes are immutable historical
evidence and must not be edited by Gate D.

## Frozen arms

The shared Gate D full-solve image contains three arms:

| ID | Arm | `gather_p` implementation |
|---:|---|---|
| 0 | `C` / control | frozen SDK 2.10 zero-filled 210-lane f32 ADD-allreduce |
| 1 | `S` / split exact | accepted Gate C 2-D `mov32`; separate 15-word `s` and `t` vertical transfers |
| 2 | `B` / batched exact | same 2-D `mov32`; one 30-word planar `s`-then-`t` vertical transfer |

All three arms preserve Gate C's planar global-vector ABI exactly:

```text
global_vector[j]       = p_s[j]
global_vector[N + j]   = p_t[j]
```

for owner `j` in `[0,104]`.  The same rule applies when `global_vector`
contains `x`.  The fused SpMV remains unchanged and reads owner `j` at
`[j,N+j]` in every arm.  Gate D does not interleave, pack, transpose, or copy
the scientific vector into another representation.

### Shared row phase

After common initialization, each PE owns `p_s` and `p_t` in its conventional
planar owner slots.  Both exact arms use the same 14-stage east/west row
exchange.  The existing stride-`N` pair DSD moves one owner's `[s,t]` words in
that order.  At the end of the row phase every PE holds the same two planar
15-word blocks:

```text
global_vector[row_base : row_base + 15]         = S row
global_vector[N + row_base : N + row_base + 15] = T row
```

### Split vertical phase (`S`)

For a selected owner row and a north/south direction, `S` performs the
accepted Gate C sequence:

1. one contiguous 15-word `mov32` for the `S` row; then
2. one contiguous 15-word `mov32` for the `T` row.

The corresponding receives store into the same planar destination blocks.
The frozen per-stage direction order is south-`S`, south-`T`, north-`S`,
north-`T`, subject to the same boundary predicates as Gate C.

### Batched vertical phase (`B`)

`B` uses one rebased planar memory DSD with the exact access map:

```text
mem4d_dsd: |rhs,i|{2,width} -> dummy[rhs*N + i]
```

Rebasing it at `&global_vector[owner_row*width]` enumerates the selected
15-word `S` row followed by the selected 15-word `T` row.  One extent-30
fabric `mov32` sends that sequence in a direction, and the matching planar
receive DSD stores it in the same final slots.  Thus the batched direction
contains exactly:

```text
S-row[0:15], T-row[0:15]
```

The per-stage direction order remains south then north.  No pack, transpose,
scratch copy, payload arithmetic, or post-receive rearrangement is permitted
inside or outside the timed exchange.

### Feasibility evidence

Before freezing this ABI, a generic source/destination probe compiled on the
pinned SDK 2.10 WSE-3 toolchain and ran on the Fabric Simulator.  It verified
that the rebased `mem4d_dsd` plus one extent-30 `fabout`/`fabin` `mov32`:

- produces the raw order `S-row[0:15]` followed by `T-row[0:15]`;
- changes only the expected planar destination slots; and
- preserves raw `-0.0` (`0x80000000`) and a quiet-NaN payload
  (`0x7fc12345`).

The probe is feasibility evidence, not a Gate D timing observation:

```text
probe result SHA-256       e6b4032a3808095b457e5b18b7dfb3e9dfe021a1d28d2a4a8f306c09aa24ade7
probe compile-log SHA-256  ffa6c38387b753c3aabdff712a575843bfed864c1982c824eed5da549b60bfaa
```

The same planar DSD subsequently passed integration compilation in the shared
asynchronous send/receive state machine.  The frozen simultaneous form uses
`@load_to_dsr_xdsr_sr` with disjoint descriptor resources: sender XDSR 0 and
scalar registers 0--2, and receiver XDSR 1 and scalar registers 3--5.  The
one-way explicit-DSR form was simulator-validated; the simultaneous form was
compile-qualified and remains subject to the retained full-solve correctness
gate.  This qualification is not a retained cycle result.  The publication
compile log and compiled-tree hashes are pinned separately before the first
retained invocation.

If the final implementation cannot retain this exact planar contract, it is a
feasibility failure under this preregistration.  A representation change,
packing path, or alternative DSD requires a new versioned preregistration
before any timing is retained.

### Causal scope of `S` versus `B`

`S` and `B` hold fixed:

- all 210 input and output bits and their planar locations;
- source-memory address order and destination-memory address order;
- payload word order (`S` row, then `T` row) on each direction;
- 14 horizontal plus six vertical dependent stages;
- neighbor colors, physical routes, direction order, and stage barriers;
- source-counted payload word-hops; and
- the completion point before unchanged SpMV arithmetic.

The intervention removes the asynchronous DSD-transfer boundary between the
two RHS rows.  It
also changes the memory-DSD shape, fabric-DSD extent, DSR setup frequency,
message/completion count, task re-entry count, and within-stage scheduling.
Those quantities cannot be separated by this experiment.  Any causal
interpretation is therefore about the complete **planar dual-RHS DSD-transfer-
batching package**.  Gate D must not call its effect a pure task, packet,
header, DSR,
memory, bandwidth, or completion cost.

## Frozen compile-time contract

The publication configuration is:

```text
target                  WSE-3 Fabric Simulator
SDK                     2.10.0
SDK SIF SHA-256         4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a
width                   15
height                  7
N                       105
MAX_DEGREE              66
MAX_GATHER_RECORDS      128
REPLACE_INTERVAL        8
```

The exact arms retain Gate C's static four-neighbor routing: exchange colors
0--7 and queues 3--6, with sender DSR 2 and receiver DSR 3 disjoint from the
vendored allreduce's DSR 1.  The batched sender uses XDSR 0/SR 0--2 and the
batched receiver uses the disjoint XDSR 1/SR 3--5, only through
`@load_to_dsr_xdsr_sr`.  The allreduce retains color 8, queue 2, and its
unmodified SDK 2.10 sources.  Memcpy retains queues 0/1.  A structural test
must pin the final color, queue, local-task-ID, DSR/XDSR/SR, and route
assignments before the first retained run.

`C`, `S`, and `B` must coexist in one compiled tree.  Arm selection is set
before the whole-solve timestamp.  The `S`/`B` predicate depth before entering
the variant column state machine must be matched.  No result may compare
separately compiled arm binaries.

### Pre-freeze SDK support-artifact materialization

With the pinned SDK, `cslc --out-routes` leaves `generated/` empty and the
first `SdkRuntime` lifecycle lazily creates three generic support executables.
Freezing the compiler output before that lifecycle would make the first
retained process mutate the compiled-tree file set.  Therefore, immediately
after compilation and before the pre-run artifact manifest is anchored, Gate D
must execute two fresh, non-retained `cs_python` setup processes in two
exclusive empty runtime directories.

The initial process performs exactly
`SdkRuntime(out, cmaddr=None, suppress_simfab_trace=True)`, `load()`, `run()`,
and `stop()`.  It performs no symbol lookup, H2D/D2H transfer, entry-point
launch, timing read, or capture.  The compiler output must initially contain no
regular file under `generated/`; the lifecycle may add exactly these files and
must remove or modify nothing:

```text
generated/MEMCPY_XY_ROUTES.elf  8024512e9f6709a390df9cbf18c02f42128da3adad44dcbd67e8f45219d8d807
generated/coord.elf             10b2713fd85969a73da3eabd69e5e282fefc95db4f595fb79d04545370a36731
generated/default.elf           dd18cded9615fd59cf2ae0907b7b1a24f95fb68b2acd626fe52ca46eca77e079
```

The verification process repeats the same no-launch lifecycle from a fresh
process and empty runtime directory.  The complete compiled-tree relative-path
to SHA-256 map must remain identical.  Both processes' JSON records, stdout
logs, and `simconfig.json`, `sim_stats.json`, and `sim.log` files are frozen in
the pre-run manifest.  A third no-simulator audit process must parse both JSON
records, require their no-launch fields and SDK identity, rehash both runtime
artifact sets, and prove
`initial-after == verify-before == verify-after == live-compiled-tree`.  The
same validation is repeated inside every retained child's pre- and post-run
frozen-state snapshots and during aggregation.  Setup cycles or host times are
ineligible for Gate D timing evidence.  Only after these checks succeed may the
nine retained arm processes begin.

The first retained Gate D phase is the full-solve comparison only.  It keeps
Gate C-equivalent whole-solve and nested-`gather_p` timestamps and adds no
per-stage timestamp calls.  Exchange-only timing and stage profiling are
possible subsequent Gate D phases, but they require an additive, separately
frozen ABI, a new compiled tree, and new result roots.  Their future values
must not be pooled with or substituted for this preregistered cohort.

## Frozen inputs and solver settings

The only scientific input is CHO105 frame zero from
`data/generated/lammps-reaxff-cho105-exact-v1`:

```text
chemistry payload SHA-256  1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83
source evidence SHA-256    9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74
source timestep            0
composition                H60/C25/O20
```

The optional one-update qualification path starts from the independently
reconstructed initial frame-zero PCG direction pair.  The retained full-solve
settings are exactly:

```text
rtol                    1e-5, converted to f32 before H2D
atol                    1e-7, converted to f32 before H2D
max_iterations          128
replacement_interval    8
total_charge             0
expected gather_p calls  43
expected stats           [43,41,43,0,0,0,6,7]
```

Both exact arms carry both owner words on every `gather_p`.  On calls 42 and
43 the inactive `s` word must remain raw `+0.0`; the schedule may not shrink
after one RHS stops.  Expected active masks are `3` for the first 41 records
and `2` for the last two.

All nine `gather_x` calls retain Gate C's planar 210-lane ADD-allreduce in all
arms.  All scalar collectives, active-mask decisions, reliable replacements,
ELL traversal, f32 operation order, final residual, charge reconstruction,
device validation, output shapes, and host checks remain unchanged.

## Required entry points and audit state

The shared image exports blocking entry points with these semantics:

```text
one_update_control()
one_update_split()
one_update_batched()
solve_control(max_iterations, rtol, atol, total_charge)
solve_split(max_iterations, rtol, atol, total_charge)
solve_batched(max_iterations, rtol, atol, total_charge)
```

It also retains timer-enable, synchronization, reference-timestamp, and Gate C
scientific output symbols.  Legacy `one_update()` and `solve()` remain control
aliases.  Each entry point fixes the arm before its outer timestamp and
unblocks the command stream only after its local completion state is final.
The one-update entry points are ABI/qualification paths in this phase; the
retained publication cohort invokes only `solve_control`, `solve_split`, and
`solve_batched`.

The full-solve path audit is replicated on every PE and has frozen shape:

```text
[mode, gather_started, control_done, split_done, batched_done, overflow]
```

with required values:

```text
C: [0,43,43,0,0,0]
S: [1,43,0,43,0,0]
B: [2,43,0,0,43,0]
```

Full-solve status identifies successful completion, row-major rank, expected
row length, and final phase.  The host validates status and path audit before
copying or interpreting scientific buffers.

## Structural schedule accounting

The following counts are frozen topology/source invariants for one complete
15x7 exact exchange.  A host structural test must recompute them rather than
trust result metadata.

| Quantity | Split `S` | Batched `B` |
|---|---:|---:|
| horizontal transmit launches | 1,470 at 2 words | 1,470 at 2 words |
| vertical transmit launches | 1,260 at 15 words | 630 at 30 words |
| total transmit launches | 2,730 | 2,100 |
| dependent stages | 20 | 20 |
| state-machine task executions per PE | 164 | 140 |
| source-counted payload word-hops | 21,840 | 21,840 |

Across the six vertical stages, `B` removes 12 sender and 12 receiver task
re-entries per PE.  Total transmit launches fall by 630, or 23.076923%;
vertical launches fall by 50%; and the specified state-machine task executions
fall by 24 per PE, or 14.634146%.  Receive operations change correspondingly.
These are structural descriptors, not measured network-packet counts or independent
causal regressors.

## Payload-traffic model

The vendored SDK route carries one allreduce lane over 1,154 data-link
traversals.  Gate D does not change lane placement or the route.

For one `gather_p`:

```text
C payload = 210 * 1,154          = 242,340 word-hops
S payload = 2 * 105 * (105 - 1) =  21,840 word-hops
B payload = 2 * 105 * (105 - 1) =  21,840 word-hops
```

For the complete frozen solve, with 43 changed `p` gathers, nine unchanged
`x` gathers, and 643 unchanged scalar lanes:

```text
C = (52*210 + 643) * 1,154
  = 13,343,702 word-hops

S = B = 43*21,840 + (9*210 + 643)*1,154
      = 3,862,202 word-hops
```

Both exact arms therefore retain Gate C's 71.055993% complete-solve modeled
payload reduction relative to control.  These counts are source-counted
payload-link traversals.  They exclude headers, routing/control wavelets,
queueing, backpressure, task activation, DSR work, completion, arithmetic, and
teardown; they are not measured bytes, bandwidth, latency, energy, or power.

## Fixed replication and run order

The retained full-solve cohort uses exactly three fresh `cs_python`
invocations per arm in this balanced Latin order:

```text
block 1: C, S, B
block 2: S, B, C
block 3: B, C, S
```

Every invocation uses a fresh exclusive runtime directory and capture path.
All nine invocations use one compiled tree and identical `simconfig.json`.
No run may be discarded, overwritten, selectively rerun, or extended because
of its timing value.  There is no early stopping.  A corrected implementation
starts a new result root and reruns all nine invocations in the frozen order.

Concurrent host work may change simulator wall-clock throughput.  Host elapsed
time and process-level `sim_stats.json` cycle totals are provenance diagnostics
only and never enter a Gate D endpoint.

## Timing definitions

All primary values use Gate C's reference-corrected, modulo-`2^48`, cross-PE
envelope construction.  Any local duration greater than or equal to `2^47`,
unordered boundary, overlapping gather record, or gather interval outside the
whole solve invalidates that capture.

For invocation `r`, arm `A`, and gather event `k`:

- `g[A,r,k]`: corrected nested `gather_p` envelope, `k` in `[0,42]`;
- `G[A,r]`: `sum_k(g[A,r,k])` over all 43 gathers;
- `F[A,r]`: corrected complete-solve envelope.

Report all three individual values, median, minimum, and maximum.  The Fabric
Simulator is expected to be deterministic; replications are a drift and
provenance gate, not samples from a physical-hardware population.  No p-value,
confidence interval, or host-wall-time speedup is computed.

## Frozen endpoints and outcome rules

The primary endpoint is the integrated changed-region difference:

```text
delta_G_BS = median_r(G[B,r] - G[S,r])
```

Required secondary endpoints are:

```text
delta_F_BS = median_r(F[B,r] - F[S,r])
delta_G_BC = median_r(G[B,r] - G[C,r])
delta_F_BC = median_r(F[B,r] - F[C,r])
delta_G_SC = median_r(G[S,r] - G[C,r])
delta_F_SC = median_r(F[S,r] - F[C,r])
```

The complete 43-event timing vector for every invocation is retained and
reported.  Eventwise `B-S` differences are secondary consistency evidence;
they are not treated as 43 statistically independent samples.

When the matched Gate D split arm is slower than control, report the recovered
fraction for the gather sum and full solve as applicable:

```text
(T[S] - T[B]) / (T[S] - T[C])
```

It is descriptive and is not an additive decomposition of the original
slowdown.

Outcome labels are predeclared:

- `B < S`: the DSD-transfer-batching package improves this implemented exact
  schedule.
- `B < S` and `B >= C`: batching helps but does not erase the matched exact
  deficit.
- `B <= C`: the batched exact path reaches or beats its matched allreduce
  control for that endpoint; equality is parity, not a speedup.
- `B >= S`: the batching-performance hypothesis is unsupported or reversed.

Historical Gate C values (`5,934` control and `6,881` exact cycles per traced
gather; `1,196,301` and `1,237,495` full-solve cycles) are planning anchors,
not acceptance thresholds.  The additive third arm and Gate D instrumentation
make the same-image Gate D control the only valid denominator.

## Fail-closed correctness gates

Performance is interpreted only after every applicable gate below passes.

### Complete-solve execution gate

- Validate status and path audit before interpreting scientific buffers.
- Require stats `[43,41,43,0,0,0,6,7]`, frozen active masks, exactly 43
  `gather_p` records, and the arm-specific path audit on every PE.
- Require uint32-bitwise equality across arms for `x`, `r`, `z`, `p`, `Ap`,
  `fresh_r`, `q`, diagnostics, metrics, stats, status semantics, `p_trace`,
  `ap_trace`, and `active_trace`, excluding only deliberately different mode
  and path-audit fields and raw absolute timestamps.
- Reconstruct every traced global `p` from owner records and require exact
  agreement between every recorded `Ap` and an independent ordered-f32 ELL
  SpMV.
- Require unused trace capacity to be raw zero and every active trace word to
  be finite.
- Require ordered, nonoverlapping nested gather intervals contained within the
  whole solve, and require all three arm-specific state machines to reach
  completion on every PE.  This retained validation, rather than the earlier
  compile probe, proves simultaneous asynchronous send/receive behavior for
  the integrated batched path.
- Scan active values for raw `-0.0`; never silently canonicalize signed zero.
  If the ADD control diverges from `mov32`, the strict three-arm parity gate
  fails and the domain boundary is reported.

### Independent chemistry gate

Agreement between arms is not correctness by itself.  Every capture must pass
the frozen independent Gate C reconstruction and ceilings:

| Diagnostic | Acceptance ceiling |
|---|---:|
| fresh residual squared, RHS `s` | `4.0051864e-7` |
| fresh residual squared, RHS `t` | `1.0520504e-8` |
| neutrality error | `2e-5 e` |
| max charge error vs f32-rounded KKT | `1e-4 e` |
| max charge error vs source | `1e-4 e` |
| stationarity infinity norm | `5e-4 eV/e` |
| scaled KKT backward error | `5e-6` |
| energy error vs rounded KKT | `2e-4 eV` |
| dipole error vs rounded KKT | `5e-4 e Angstrom` |

The host independently reconstructs final `b-Hx`, thresholds, constrained
charge, neutrality, rounded-f32 and dense-f64 KKT references, energy, and
dipole.  Existing Gate C host tolerances for ordered-host `x` and `q` remain
unchanged.

### Replication and provenance gate

- Within each arm, scientific manifests, all 43 corrected gather envelopes,
  their sum, and the corrected full-solve envelope must reproduce exactly
  across all three invocations.
- If corrected cycles do not reproduce, retain every run and label the timing
  cohort inconclusive; do not remove an outlier or substitute host time.
- Require identical source, input, compiled-tree, compiler-output,
  `simconfig.json`, and SDK hashes across all nine invocations.
- Record lossless captures, compile log, simulator log/stat/config, exclusive
  child records, aggregate record, source hashes, and complete artifact
  manifest.
- Reload captures with pickle disabled and repeat every validation in a
  separate aggregate process.

A Gate D protocol/correctness pass is reported separately from whether a
performance hypothesis is supported.  A valid negative or reversed batching
effect is a completed experiment, not a failed run.

## Freeze and amendment rule

### Pre-retained amendment record -- 2026-07-20

This document supersedes the pre-amendment ABI whose SHA-256 was
`0878771281a81668aa6615e79a83d36e4d014ff6010acdc3ff630b910c366f0a`.
A non-retained qualification exposed deterministic first-use creation of the
three SDK support ELFs listed above: the child correctly rejected the resulting
compiled-tree mutation before saving a capture.  No retained invocation had
begun.  The amendment adds only the explicit pre-freeze materialization,
cross-pass evidence audit, and associated provenance tests.  It changes no
arm implementation, retained order, timing endpoint, input, solver setting,
correctness threshold, traffic formula, outcome rule, or timing-eligibility
rule.  Qualification timing remains ineligible and is not Gate D evidence.

Implementation may undergo compile and correctness-only qualification before
source hashes are frozen, but qualification timing may not be used or reported
as Gate D evidence.  Before the first retained timing invocation, hash the ABI,
layout, PE source, runner, wrapper, vendored inputs, tests, SDK image, compiler
output, and compiled tree into the result root.

After the first retained timing invocation, any source, compile parameter,
run order, endpoint, threshold, traffic formula, or validation change
invalidates that result root.  A change requires a new preregistration revision
and a complete rerun; it may not be folded silently into Gate D.

## Claim boundary

If correctness, provenance, and timing gates pass, Gate D can establish only
the following narrow class of statements:

- for finite CHO105 frame-zero data, frozen solver settings, this fixed 15x7
  WSE-3 Fabric Simulator image, and Gate C's planar representation, combining
  each direction's `S` and `T` row DSD transfers changes implemented
  `gather_p` and/or full-solve corrected cycles while preserving audited
  PCG/QEq execution;
- the `S`-versus-`B` comparison holds exact output, planar placement, payload
  address order, wire word order, physical routes, 20-stage dependency depth,
  and source-counted payload word-hops fixed; and
- any observed effect belongs to the complete DSD-transfer-boundary, DSD-setup,
  task-re-entry, completion, and within-stage scheduling package defined here.

Gate D cannot establish a pure task-activation, header, DSR, memory, diameter,
bandwidth, or traffic-to-latency coefficient.  It cannot establish physical
WSE-3 latency, throughput, power, or energy; behavior for another frame,
molecule, tolerance, rectangle, or system size; trajectory performance;
scaling or a crossover point; or arbitrary-bit equivalence of the f32 ADD
control.

A later scaling gate may use a Gate D schedule only after selecting and
freezing it in a new preregistration.  Gate D results alone must not be
extrapolated to 210-, 420-, or 840-atom systems.
