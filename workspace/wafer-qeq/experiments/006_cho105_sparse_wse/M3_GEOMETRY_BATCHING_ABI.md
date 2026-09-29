# M3 Gate E-A preregistration: reciprocal-geometry dual-RHS batching

## Frozen status and question

This document freezes Gate E-A before any Gate E-A device timing is inspected.
Historical Gate D results are already known and motivate this experiment; they
are not Gate E-A observations. Gate D sources, compiled artifacts, captures,
records, and evidence remain immutable.

Gate E-A asks:

> At fixed CHO105 frame-zero chemistry and fixed atom count, does planar
> dual-RHS DSD-transfer batching reduce implemented `gather_p` cycles relative
> to the split exact schedule in every preregistered nondegenerate factor
> rectangle, and how does the effect change across reciprocal orientations?

This is a finite deterministic rectangle/orientation ablation on the WSE-3
Fabric Simulator. It is **not** a system-size, trajectory, chemistry-family,
physical-hardware, or asymptotic scaling experiment.

## Why this gate is executable now

The repository contains one source-exact, source-evidenced chemistry dataset
that supports a nondegenerate two-dimensional one-atom-per-PE mapping:
`lammps-reaxff-cho105-exact-v1`. Its `105 = 3*5*7` atom count admits six
oriented factor rectangles with both dimensions greater than one. The local
`prehardening` and `replay` copies have the same payload hashes and are not new
systems. The available 17-atom pentane input admits only degenerate 1x17 or
17x1 mappings; one is rejected by the vendored allreduce and the other has no
vertical transfer to batch.

No source-exact interacting CHO210/420/840 or second chemistry-family payload
exists locally. Byte replication, block-diagonal tiling, or synthetic matrices
must not be described as chemistry scaling. Genuine size and chemistry
generalization is deferred to a later, separately preregistered gate after new
LAMMPS exports and provenance evidence exist.

## Frozen inputs and numerical settings

The only retained scientific input is source timestep zero of CHO105:

```text
dataset ID                    lammps-reaxff-cho105-exact-v1
composition                   H60/C25/O20
N                             105
MAX_DEGREE                    66
chemistry payload SHA-256     1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83
source evidence SHA-256       9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74
source frame SHA-256          7a509f950878c3b703b19c4f951d8c6ba78ba8f881d6c32f2aa577041572f2a2
source timestep               0
initial auxiliary vectors     raw +0.0 cold start
rtol                          f32 2e-6, bits 0x360637bd
atol                          f32 1e-7, bits 0x33d6bf95
maximum updates               128
replacement interval          8
total charge                  f32 +0.0
MAX_GATHER_RECORDS            128
```

Gate D's `rtol=1e-5` is not reused. Pre-timing host qualification showed that
several alternative reduction geometries fail at least one frozen chemistry
gate at that tolerance. The existing M2 gate-safe `rtol=2e-6` setting passes
all six layouts and is frozen here before any Gate E-A device timing.

The reproducible host/structure record is
`M3_GEOMETRY_BATCHING_HOST_QUALIFICATION.json`, SHA-256
`7b8abe3ec7538a1f2c9e02a76f06e93155d6cb87370f534dc2bb937685148207`.
Its generator is `m3_geometry_batching_model.py`, SHA-256
`22b100f20f973b72f5d5001b040becc65c7926fd49ec0c25b56109be8a7a0611`.
The prospective correction made after the first untimed R1 qualification
failure and before any retained timing is frozen in
`M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_1.md`, SHA-256
`a19571cc1e5970b58c6ad8c76d3593bf46dc87b6a3017fba93ade0e744947ea4`.
The prospective inactive-diagnostic correction made after the next untimed
R1 qualification failure and still before retained timing is frozen in
`M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_2.md`, SHA-256
`407d0e1acf35da5e16c1920c9aab77c4f9b775c91d28d9b11173322d8a552ef6`.
The prospective terminal-refresh scalar correction made after the third
untimed R1 qualification failure and still before retained timing is frozen in
`M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_3.md`, SHA-256
`a3f9aae42f9165704773eaee0f4436e8188f65ee8d0f425a0750426b72761f2b`.

## Frozen rectangle matrix

The complete matrix is:

| ID | Rectangle | Reciprocal pair | Stages | Fabric dimensions | Offset |
|---|---:|---:|---:|---:|---:|
| R1 | 3x35 | R1/R2 | 36 | 10x37 | 4,1 |
| R2 | 35x3 | R1/R2 | 36 | 42x5 | 4,1 |
| R3 | 5x21 | R3/R4 | 24 | 12x23 | 4,1 |
| R4 | 21x5 | R3/R4 | 24 | 28x7 | 4,1 |
| R5 | 7x15 | R5/R6 | 20 | 14x17 | 4,1 |
| R6 | 15x7 | R5/R6 | 20 | 22x9 | 4,1 |

The 1x105 and 105x1 factors are excluded a priori because they are degenerate
for this intervention and width one is incompatible with the frozen vendored
allreduce. No rectangle may be added, dropped, replaced, padded, or reordered
after retained timing begins.

Each rectangle has a separate compiled image because compile-time width and
height differ. All three arms for one rectangle must coexist in that one image.
Within a reciprocal pair, N, stage depth, allreduce link count, exact-arm
payload word-hops, and batched launch/task counts match. Transposition changes
direction-specific message extents, split counts, physical orientation, and
the float32 scalar-reduction association.

## Geometry-specific ordered-f32 oracles

The vendored scalar allreduce reduces west-to-east within rows and then
north-to-south across row partials. At each stage, the last PE begins with its
own local accumulator and then receives indices zero through n-2. Changing the
rectangle therefore changes floating-point association and can change the PCG
path. Gate E-A explicitly does not assume Gate D's 43 gathers or
cross-rectangle bit identity.

The frozen pre-timing ordered-f32 oracles are:

| ID | Expected stats `[K,Is,It,Ss,St,Sq,Rs,Rt]` | K |
|---|---|---:|
| R1 | `[51,50,51,0,0,0,7,8]` | 51 |
| R2 | `[51,50,51,0,0,0,7,8]` | 51 |
| R3 | `[51,49,51,0,0,0,7,8]` | 51 |
| R4 | `[51,50,51,0,0,0,7,8]` | 51 |
| R5 | `[51,50,51,0,0,0,7,8]` | 51 |
| R6 | `[50,50,50,0,0,0,7,7]` | 50 |

The host-qualification JSON freezes each geometry's metrics bits, auxiliary
and charge hashes, and independent chemistry-gate values. A retained device
capture must match its geometry-specific ordered-f32 oracle and path counts.
Any mismatch is a failure; the expected path must not be edited to follow a
device observation.

Strict uint32 bitwise scientific equality is mandatory across C/S/B and all
three repetitions **within one rectangle**. Cross-rectangle bitwise equality
is neither expected nor required. Every rectangle must independently pass the
same dense-f64 chemistry and ordered-f32 reconstruction gates.

## Frozen arms and causal contrast

Each rectangle contains the same three Gate D arms:

| ID | Arm | `gather_p` implementation |
|---:|---|---|
| C | control | SDK 2.10 zero-filled `2N`-lane f32 ADD-allreduce |
| S | split exact | planar exact `mov32`; separate S and T vertical transfers |
| B | batched exact | same planar exact route; one S-then-T vertical transfer |

The byte-identical Gate D PE source is reused. The new layout may generalize
only the allowed compile-time rectangle assertion; it may not change the
scientific solver or transfer state machine.

Within a rectangle, S versus B holds fixed:

- every scientific input bit and one-atom-per-PE mapping;
- planar owner addresses and on-wire S-then-T word order;
- horizontal transfers, neighbor colors, physical links, and direction order;
- total dependent stage count and stage barriers;
- exact source-counted payload word-hops; and
- solver arithmetic, stopping logic, and completion point.

The intervention removes the DSD-transfer boundary between the two vertical
RHS rows. It also changes DSD shape and extent, DSR setup frequency, transfer
launches, completion count, task re-entry, and scheduling. The causal estimand
is the complete **planar dual-RHS DSD-transfer-batching package**, not a pure
task, packet, header, DSR, memory, latency, or bandwidth coefficient.

Across rectangles, only finite generalization is measured. Geometry changes
scalar reduction association, direction allocation, routes, message extents,
and scheduling together. Cross-rectangle and transpose trends are descriptive
and must not be presented as isolated causal coefficients.

## Frozen structural accounting

For an oriented `w x h` rectangle with `N=wh=105`, one exact gather has:

```text
horizontal launches       N(w-1), extent 2
split vertical launches   2N(h-1), extent w
batched vertical launches N(h-1), extent 2w
split total launches      N[(w-1)+2(h-1)]
batched total launches    N[(w-1)+(h-1)]
split tasks per PE        7(w-1)+11(h-1)
batched tasks per PE      7(w+h-2)
S payload word-hops       2N(N-1) = 21,840
B payload word-hops       2N(N-1) = 21,840
```

The vendored allreduce route for one lane is counted from source as:

```text
row reduction      h*w(w-1)/2
column reduction   w*h(h-1)/2
broadcast          (h-1)+h(w-1) = N-1
```

The preregistered values are:

| Rect. | Route links/lane | C hops/gather | Horiz. launches | S vertical | B vertical | S total | B total | S/B tasks per PE |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3x35 | 1,994 | 418,740 | 210 | 7,140 | 3,570 | 7,350 | 3,780 | 388/252 |
| 35x3 | 1,994 | 418,740 | 3,570 | 420 | 210 | 3,990 | 3,780 | 260/252 |
| 5x21 | 1,364 | 286,440 | 420 | 4,200 | 2,100 | 4,620 | 2,520 | 248/168 |
| 21x5 | 1,364 | 286,440 | 2,100 | 840 | 420 | 2,940 | 2,520 | 184/168 |
| 7x15 | 1,154 | 242,340 | 630 | 2,940 | 1,470 | 3,570 | 2,100 | 196/140 |
| 15x7 | 1,154 | 242,340 | 1,470 | 1,260 | 630 | 2,730 | 2,100 | 164/140 |

S and B have identical exact payload word-hops in every cell. For validated
geometry-specific stats, let `K=stats[0]` and let
`R=max(stats[6],stats[7])` be the number of shared refresh paths. Source audit
of the unchanged full-solve call graph gives:

```text
control allreduce lanes      L = 433 + 224K + 214R
replaced gather_p lanes          2NK
unchanged allreduce lanes        L - 2NK
control full-solve hops          L * route_links_per_lane
S/B full-solve hops              K*21,840 + (L-2NK)*route_links_per_lane
```

The runner must recompute these quantities from each validated geometry
oracle/capture; Gate D's fixed 11,563-lane total must not be copied when K or
refresh counts differ. Counts remain source-derived payload-link traversals,
not measured bytes, packets, bandwidth, latency, throughput, energy, or power.

## Compile and untimed qualification gate

Before retained timing, all six layouts must pass:

1. compile-only qualification with the pinned WSE-3 SDK 2.10 SIF;
2. an initial and verification no-launch runtime-support materialization;
3. compiled-tree, route, parameter, resource, and artifact audits; and
4. one fresh untimed correctness invocation per arm and rectangle.

Untimed correctness qualification must not enable the device timer, copy timer
symbols, calculate envelopes, or emit cycle values. Its C/S/B scientific and
path outputs must pass the same geometry-specific parity, trace, and chemistry
gates used by retained captures. Qualification evidence is retained, but it is
not timing evidence.

Only R6 has compiled historically. The other five are plausible because N,
MAX_DEGREE, trace storage, colors, queues, and per-PE scientific storage do not
change, but feasibility is not assumed. If any layout fails this qualification,
Gate E-A v1 is aborted before retained timing. A different matrix or source
requires a new versioned preregistration; successful layouts may not be timed
as a rescued subset under this ABI.

The pinned SDK artifact is:

```text
target                 WSE-3 Fabric Simulator
SDK                    2.10.0
SDK SIF SHA-256        4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a
REDUCE_COLOR_ID        8
REPLACE_INTERVAL       8
MAX_GATHER_RECORDS     128
```

## Frozen retained schedule

The schedule file is `m3_geometry_batching_schedule.json`, SHA-256
`fbf2eccd519fbe9ce7b780db5607dcd11bf23dda76f6aa54c3af7c8f06433369`.
Its expansion rule produces exactly 54 fresh processes:

```text
block A: R1,R2,R3,R4,R5,R6; within each rectangle C,S,B
block B: R4,R3,R6,R5,R2,R1; within each rectangle S,B,C
block C: R5,R6,R1,R2,R3,R4; within each rectangle B,C,S
```

Each arm occupies each within-rectangle order position exactly once. Every
rectangle occupies three distinct global positions, and each reciprocal pair
has aggregate global position 21 with its order reversed in block B.

Every invocation uses an exclusive fresh `cs_python` process, Python cache,
runtime directory, and capture path. All six compiled trees and their generic
runtime support artifacts are completed and frozen before the first retained
invocation. Concurrent host work may change wall-clock completion time; host
elapsed time and `sim_stats.json` totals are provenance diagnostics only and
never enter an endpoint.

## Timing construction

For rectangle `r`, block `b`, arm `A`, and implemented gather event `k`:

- `K_r`: frozen geometry-specific gather count, identical across its arms and
  blocks;
- `g[A,r,b,k]`: corrected modulo-`2^48` cross-PE envelope for event `k`;
- `G[A,r,b] = sum_k g[A,r,b,k]`;
- `F[A,r,b]`: corrected complete-solve envelope.

The timestamp reference correction uses that rectangle's `w+h-2` depth and
rank coordinates. Every gather must be ordered, nonoverlapping per PE, and
contained inside the whole-solve interval. Unused records must remain raw
zero. Raw timestamps are not required to be equal across repetitions; derived
envelopes are expected to be deterministic.

## Primary endpoint and decision rule

For each rectangle:

```text
d_r = median_b[(G[B,r,b] - G[S,r,b]) / K_r]
```

All three paired block values, their integer numerators, and `d_r` are
reported. Division by K is normalization for differing implemented scientific
paths; it does not turn gather events into independent samples.

The single preregistered robust decision is:

```text
D_worst = max_r d_r
support universal finite-grid benefit iff D_worst < 0
```

This conclusion is eligible only if all six layouts and all 54 captures pass
correctness, provenance, and deterministic-timing gates. No pooling, weighting,
layout exclusion, or alternate endpoint may rescue a failed primary rule.

## Secondary endpoints

For every rectangle, report:

- raw paired `G_B-G_S` and `F_B-F_S` cycles;
- split-denominator percentage changes;
- `B-C` and `S-C` gather-sum and full-solve deltas;
- recovered fraction `-(B-S)/(S-C)` only where `S-C>0`;
- every individual full-solve value and per-event vector;
- per-event sign consistency as a descriptive diagnostic; and
- cycles saved per removed source-counted transfer launch as a descriptive
  ratio, never a pure per-launch coefficient.

For the three reciprocal pairs, report the preregistered orientation contrasts:

```text
d_(3x35) - d_(35x3)
d_(5x21) - d_(21x5)
d_(7x15) - d_(15x7)
```

A negative contrast means the tall orientation obtained a larger batching
benefit. Also report arm-specific transpose timing differences. These are
finite paired-layout descriptions, not statistical replications or isolated
geometry effects. A crossover against C may be claimed only at an actually
measured layout where `B<=C`; no interpolation is permitted.

No p-values, confidence intervals, standard errors, or aspect-ratio regression
may treat blocks, events, rectangles, or reciprocal pairs as independent
physical or chemistry samples. The three blocks are drift/provenance checks.

## Correctness, chemistry, and provenance gates

Every retained capture must pass all of the following before timing is
interpreted:

- exact dataset, frame, layout ID, compile parameters, source hashes, compiled
  tree, SDK SIF, schedule, and `simconfig.json` bindings;
- geometry-specific expected stats, K, active masks, successful status, and
  arm-specific path-audit counters;
- strict uint32 bitwise equality of all scientific arrays, diagnostics,
  metrics, stats, status, and available traces across C/S/B within a block;
- strict bitwise equality of scientific outputs and derived envelopes across
  the three repetitions of one arm/rectangle;
- an active-payload signed-zero scan, with no canonicalization fallback;
- finite used traces and raw-zero unused records;
- independent ordered-f32 SpMV reconstruction for every recorded direction;
- independent fresh-residual and threshold reconstruction;
- dense-f64 constrained-KKT validation and the existing M1 chemistry limits;
  and
- frozen-state rehashing before and after every child, aggregation, and
  byte-exact regenerated-result verification.

Cross-rectangle arrays are validated independently and must not be compared
bitwise as a correctness condition.

## Fail-closed execution and rerun policy

- A compile or untimed-qualification failure aborts v1 before retained timing.
- A failed retained invocation invalidates the complete 54-run result root.
- A repair starts a new root and repeats all 54 invocations in the frozen order.
- No outlier may be removed and no invocation may be selectively rerun.
- Any derived-cycle nondeterminism makes the affected geometry timing
  inconclusive and suppresses the universal primary conclusion.
- Any source, schedule, SDK, compiled-tree, dataset, or manifest mismatch
  invalidates the entire campaign.
- Partial valid layouts may be shown only as explicitly incomplete engineering
  diagnostics; they cannot support the preregistered primary claim.

## Claim boundary

If the gate passes, the strongest allowed statement is:

> For source-exact CHO105 frame zero, the frozen gate-safe solver settings, and
> all six preregistered nondegenerate factor rectangles on the WSE-3 Fabric
> Simulator, planar dual-RHS DSD-transfer batching reduced corrected cycles per
> implemented `gather_p` relative to the matched split exact schedule while
> preserving audited within-layout scientific bits and identical exact-arm
> payload word-hops.

The result does not establish physical WSE-3 latency, throughput, variability,
energy, or power; arbitrary full-wafer behavior; system-size, frame-trajectory,
or chemistry-family generalization; asymptotic complexity; or a pure task,
message, DSR, route, memory, latency, or bandwidth coefficient.
