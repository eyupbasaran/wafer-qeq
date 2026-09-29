# WaferQEq QEq-to-packing bridge successor v1

Date: 2026-07-27

Status: development successor; unactivated; evidence-ineligible

This document adds an interpretation and experiment boundary. It does not
amend, activate, or relax
[`CHEMISTRY_COHORT_DESIGN_2026-07-26.md`](CHEMISTRY_COHORT_DESIGN_2026-07-26.md),
the C0 interchange contract, or any frozen experiment. Exact cohort identities,
null counts, bin boundaries, minimum effect sizes, hashes, and seeds still
require a machine-readable freeze before protected data are inspected.

## 1. Decision

The valid chemistry bridge is a **distinct-source/common-terminal** mechanism:
two atom values can both be required by a third atom and their multicast trees
can therefore acquire a common directed suffix after placement.

It is not a same-source mechanism. Under the present one-atom-per-PE mapping,
different atoms remain different value sources even when they have a common
consumer.

Three questions must remain separate:

| Question | Eligible study | Claim ceiling |
|---|---|---|
| Can an exact abstract optimizer require a paired reroute only when a shared suffix fits in one batch? | planted 3-by-3 development regression | one-fixture exact abstract strict-pair/capacity interaction |
| Does this distinct-source/common-terminal substrate occur in unmodified QEq graphs more often than an outcome-free null predicts? | source-exact structural cohort | external validity of the substrate |
| Does the complete production compiler reduce complete-QEq simulator cycles on those workloads? | full source-exact compiler cohort | full-compiler Fabric Simulator effect |

Success in one row does not imply success in another. Physical WSE-3 runtime is
a fourth question requiring a separately frozen device protocol.

## 2. Exact C0 demand semantics

The normative source is
[`C0_QEQ_OPERATOR_INTERCHANGE_V2_2026-07-26.md`](C0_QEQ_OPERATOR_INTERCHANGE_V2_2026-07-26.md),
especially its current-frame logical-demand section.

For frame \(f\), let \(N_f(u)\) be the sorted set of distinct, nonself atom
neighbors of atom \(u\). It is constructed as follows:

1. validate the explicit-image QEq operator and its independent raw-source
   reconstruction;
2. only then collapse image multiplicity to sorted unique undirected endpoint
   pairs;
3. expand every undirected pair into both directed source/consumer relations;
4. use only the current frame, with no trajectory union and no future-frame
   access; and
5. apply placement only downstream of the C0 demand record.

For an injective atom-to-PE placement \(\pi_f\), atom \(u\) becomes exactly one
compiler value:

```text
value_id       = canonical rank of atom u
source_pe      = pi_f(u)
terminal_pes   = sorted({pi_f(u)} union {pi_f(v): v in N_f(u)})
payload_words  = 2
```

Including the source in `terminal_pes` is the current `ValueDemand` IR
convention; it does not create self traffic. The two words are the simultaneous
PCG search-direction fields `search_direction_s` and `search_direction_t`.
They are one inseparable fused payload for this bridge, not two separately
routed values. Splitting and rebatching those fields is a different,
Gate-D-style ablation.

Consequently, values rooted at distinct atoms \(u\) and \(v\) have a legitimate
common terminal precisely when some atom \(w\) lies in
\(N_f(u)\cap N_f(v)\). Multiple periodic images of one endpoint pair can
change the local operator coefficient, but after C0 validation they do not
create duplicate communication values.

Version-1 `WAFERQEQ_QEQ_SYSTEM` data do not carry recoverable integer lattice
image identity. Rounding a displacement or applying a minimum-image rule
cannot promote them to source-exact v2 data.

## 3. CHO105 design-only substrate audit

This audit is bound to:

```text
dataset_id = lammps-reaxff-cho105-exact-v1
source-evidence SHA-256 =
  9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74
atoms = 105
frames = 16
```

The retained payload is described in
[`experiments/006_cho105_sparse_wse/README.md`](../../experiments/006_cho105_sparse_wse/README.md).
For this diagnostic only, each frame's endpoint tags were converted to a
simple undirected adjacency after dropping multiplicity. Atom order was the
sorted retained atom-ID order and the diagnostic placement was the existing
row-major 15-by-7 mapping
\(\pi(i)=(i\bmod 15,\lfloor i/15\rfloor)\).

For distinct sources \(u<v\) and a common neighbor \(w\), the
placement-realized suffix predicate was:

```text
(x_u = x_v
 and min(y_u,y_v) < y_w < max(y_u,y_v)
 and abs(x_w-x_u) >= 2)
or
(y_u = y_v
 and min(x_u,x_v) < x_w < max(x_u,x_v)
 and abs(y_w-y_u) >= 2).
```

For the two dimension orders, this predicate gives equal Manhattan terminal
depths and a candidate common suffix of at least two directed links. It is
computed without a schedule, objective, optimizer trace, or selected compiler
outcome.

| Design-only diagnostic | Frame 0 | Range over 16 frames |
|---|---:|---:|
| possible unordered source pairs | 5,460 | 5,460 |
| source pairs with at least one common neighbor | 4,767 | 4,767--4,775 |
| `(u,v,w)` common-neighbor triples | 91,837 | 91,733--92,025 |
| triples passing the suffix predicate | 2,578 | 2,572--2,581 |
| distinct source pairs passing the predicate | 557 | 555--557 |
| distinct focal source atoms in passing triples | 104 | 104 |

These counts establish only that CHO105 contains abundant local substrate.
They are not independent samples, enrichment results, full-tree matches,
compiler results, or publication evidence. In particular,
\(\sum_{u<v}|N_f(u)\cap N_f(v)|=\sum_w {d_f(w)\choose2}\), so the raw triple
count is fixed by the degree sequence and cannot itself show enrichment under
a degree-preserving null.

A frame-0 exploratory lift of every atom's complete neighbor demand into
row-major XY/YX union trees found only one of 105 individual values with equal
complete-tree XY/YX edge counts, and no passing focal pair for which both
values had that equality. Therefore the 2,578 local triples must not be called
naturally occurring matched whole-tree assay instances.

The entire audit is permanently evidence-ineligible for source-exact claims:
the retained export is format v1, the audit was designed after inspecting
development data, and no whole-parent cohort was frozen.

## 4. Deliberately separate evidence layers

### 4.1 Exact 3-by-3 abstract strict-pair successor

The current development successor is a 3-by-3, distinct-source/common-consumer
core. In semantic coordinates its sources are \(s_0=(1,1)\) and
\(s_1=(2,1)\), and its common compiler terminal, representing the consumer,
is \(t=(0,0)\):

```text
I0: (1,1) -> (1,0) -> (0,0)
A0: (1,1) -> (0,1) -> (0,0)

I1: (2,1) -> (2,0) -> (1,0) -> (0,0)
A1: (2,1) -> (1,1) -> (0,1) -> (0,0)
```

The directed cross-role overlap counts in state order II, AI, IA, AA are
`1,0,0,2`. Every state has five transfer events. For payload width \(p\),
every state has \(5p\) payload word-hops and \(3p\) transit-only resident
words. The exact scientific tuple order is:

```text
(occupied_epochs,
 launched_batches,
 maximum_directed_link_batches,
 payload_word_hops,
 transit_resident_words)
```

The regression-tested fixed-tree optima are:

| \(p\) | Batch capacity | II | AI | IA | AA |
| ---: | ---: | --- | --- | --- | --- |
| 1 | `2p=2` | `(3,4,1,5,3)` | `(3,5,1,5,3)` | `(3,5,1,5,3)` | `(3,3,1,5,3)` |
| 1 | `p=1` | `(3,5,2,5,3)` | `(3,5,1,5,3)` | `(3,5,1,5,3)` | `(3,5,2,5,3)` |
| 2 | `2p=4` | `(3,4,1,10,6)` | `(3,5,1,10,6)` | `(3,5,1,10,6)` | `(3,3,1,10,6)` |
| 2 | `p=2` | `(3,5,2,10,6)` | `(3,5,1,10,6)` | `(3,5,1,10,6)` | `(3,5,2,10,6)` |

All fixed-tree solves returned `optimal`. The current registered development
portfolio emits exactly one nonidentity candidate per focal role,
`pruned-xy`, and those candidates are exactly `A0,A1`. At capacity `2p`, for
both tested payloads \(p=1,2\):

- the one-value optimizer remains at II with no descent step and objective
  `(3,4,1,5p,3p)`;
- the two-value optimizer accepts one paired `pruned-xy,pruned-xy` move and
  reaches AA with objective `(3,3,1,5p,3p)`; and
- the independent result certifier accepts both optimizer records.

At capacity `p`, the capacity-dependent pair advantage is absent: the
one-value and two-value optimizers both finish at the same canonical IA state
with objective `(3,5,1,5p,3p)`. These assertions are regression-tested exact
abstract scheduler/optimizer facts, not reconstructed simulator
measurements.

This fixture proves only that the implemented bounded abstract optimizer has
one strict pair under these supplied trees, profile, and development
authorization. It does not prove that complete unmodified QEq trees contain
the pattern, that a protected cohort has nonzero prevalence, that the
production compiler improves simulator cycles, or that WSE-3 hardware is
faster.

### 4.2 Structural 4-by-5 matched control

The earlier 4-by-5 branch remains useful only as an outcome-free structural
control. It has distinct sources \(s_0=(1,0)\), \(s_1=(1,4)\), common
terminal \(t=(3,2)\), and one shared candidate portfolio. Its main
alternatives share `(1,2)->(2,2)->(3,2)`; its balanced sham alternatives
have equal four-hop lengths and no shared directed link. Main and sham
overlap vectors are respectively `0,0,0,2` and `0,0,0,0`, and every state
has eight events, eight unit-payload word-hops, and transit proxy six.

The source contract explicitly records:

```text
essential_pair_claimed = false
a2_over_a1_advantage_claimed = false
optimizer_critical_pair_status = unresolved
current_production_generator_presence_claimed = false
```

This demotion is substantive. A separate development replay, not part of the
structural contract, found that the unilateral scientific components tie II
and the deterministic selection-byte tie-break can accept one unilateral
state before reaching AA through two one-value moves. The current generator
also does not emit the balanced sham pair. Therefore the 4-by-5 record is not
an executable critical-pair result, not a production candidate-generation
result, and not evidence for A2 over A1. Its canonical structural-record
SHA-256 is
`adada9f2894ffa1261ab719a5f4152706b8bd051eb72cd1d5215d85ad099c1d9`.

### 4.3 Real-QEq external validity and full-compiler effect

The chemistry study uses unmodified, explicit-integer-v2 current-frame demand
graphs. It does not plant a motif, colocate atoms, delete nonfocal terminals,
or impose the artificial `p` versus `2p` capacity intervention for its
headline result.

It has two stages:

1. **Structural external validity:** measure the outcome-free graph and
   placement substrate defined below against frozen nulls.
2. **Full-compiler effect:** compile every value and every terminal using the
   production candidate generator, verifier, scheduler, and actual fixed
   device profile. Compare full A2 with a packing-off singleton-batch
   ablation, the strongest globally selected compile-legal control, and the
   controls already required by the chemistry cohort design.

The full-compiler study does not require complete focal trees to match the
planted assay. It must report complete-tree edge counts, terminal depths,
word-hops, transit residence, congestion, and management cost rather than
adjusting them away. A positive cycle result is a full-system result; it may
be described as consistent with the planted packing mechanism only when the
structural gate and the packing-off ablation also pass.

The existing CHO105 Gate D is a separate calibration anchor: at fixed modeled
word-hops, fused dual-RHS transfer batching reduced the split-transfer gather
envelope by 16.317935% and complete-solve cycles by 4.286307%, while remaining
slower than the all-reduce control. It demonstrates that batching can matter
on the Fabric Simulator, not that the new cross-value mechanism occurs or that
A2 wins.

## 5. Outcome-free metrics and nulls

For each frame define \(C_f(u,v)=N_f(u)\cap N_f(v)\).

### Graph metric

```text
common_pair_fraction_f =
  count{u<v : C_f(u,v) is nonempty} / choose(n_f,2)
```

The common-neighbor triple count is retained as a checksum and descriptive
load measure, not an enrichment statistic under a degree-preserving null.

### Placement-realized suffix metrics

Apply the frozen axis-normalized predicate from Section 3 to all
\((u,v,w)\). For each passing source pair choose one witness by the
outcome-free order:

```text
(source_atom_lo, source_atom_hi, terminal_atom_id,
 normalized_orientation, directed_path_bytes)
```

Let \(\ell_f(u,v)\) be that witness's common-suffix link count.

```text
suffix_pair_fraction_f =
  count{passing source pairs} / choose(n_f,2)

suffix_edge_mass_f =
  sum_over_passing_pairs(ell_f(u,v)) / choose(n_f,2)
```

The fused-payload word mass is exactly twice the unweighted edge mass. A
secondary schedule-free candidate metric may count pairs for which frozen,
isometry-equivariant production families emit a common directed suffix.
Candidate generation for this metric may not read incumbent schedules,
congestion prices, objectives, or optimizer state.

None of these metrics asserts complete-tree nuisance matching. Complete I/A
edge counts, maximum terminal depths, word-hops, transit words, and all shared
edges must be emitted alongside any candidate-level count.

### Nulls

Use two separately interpreted null families:

1. deterministic undirected double-edge swaps preserving degrees, element-pair
   counts, and frozen periodic-distance bins, with mixing diagnostics and
   failure retention; and
2. deterministic random injective placements on the same mesh, optionally
   element-stratified by a rule frozen before held-out access.

The exact replicate count, distance-bin edges, swap budget, mixing threshold,
and domain-separated seeds are freeze fields. Null construction, witness
selection, and cohort partitioning must be invariant to input enumeration,
call order, and `PYTHONHASHSEED`.

Frame metrics are summarized first within the complete
`source-system x condition x replication x trajectory-seed` parent. All
frames and derived placements from one parent remain in one partition.
Inference and bootstrap resampling operate over parents, never frames.

## 6. Advance and stop gates

The bridge advances to protected structural evaluation only if:

1. every frame is an explicit-integer-v2 C0 candidate with independent
   raw-source reconstruction and exact demand-graph transduction;
2. producer and independent verifier agree on graph, placement, witness, and
   null records; and
3. a development-only power analysis freezes nonzero minimum effect floors
   for both suffix metrics before held-out access.

The distinct-source substrate is supported only if, on held-out whole-parent
summaries:

- both `suffix_pair_fraction` and `suffix_edge_mass` exceed their matched-null
  centers in at least 80% of parent groups;
- the whole-parent paired-bootstrap lower 95% bound is above zero for both
  real-minus-null differences; and
- both differences exceed their preregistered practical-effect floors.

Failure stops the chemistry-mechanism generalization claim. The negative
structural result and all failed parents remain reportable.

Attribution of a real full-compiler improvement to this packing bridge stops
if any of the following occurs:

- schedule-aware or outcome-aware information enters witness or null
  construction;
- schedule-free production candidates show no common-suffix opportunity in
  more than 20% of otherwise valid parent groups;
- the fixed-profile packing-off ablation removes no material simulator-cycle
  advantage;
- a stronger compile-legal control removes the advantage;
- complete-QEq numerical gates disagree; or
- the chemistry cohort's existing cycle, regime, bootstrap, or management-cost
  gates fail.

No threshold may be weakened after a protected metric or simulator result is
inspected.

## 7. Colocation and coarsening are not a rescue

Assigning multiple atoms to one PE would make distinct atom values share a
physical source, but it would also change placement injectivity, PE compute,
local memory, endpoint pressure, route availability, and the scheduling
problem. It would manufacture the old same-source motif rather than show that
the motif exists under the current QEq mapping.

Therefore:

- no colocation or multi-atom-per-PE coarsening may rescue the planted assay or
  the chemistry bridge;
- no result from such a mapping may be pooled with the one-atom-per-PE study;
  and
- a future coarsened scaling mode requires its own protocol, occupancy model,
  compute/memory accounting, controls, and claim identity.

## 8. Evidence boundary and immediate implementation order

Host structural counts establish no WSE performance. Fabric Simulator can
support correctness, mapping, communication behavior, memory feasibility,
cycle counts, and controlled relative cycle comparisons. It cannot support
physical runtime, throughput, full-wafer scaling, energy, or production
time-to-solution.

The implementation order is:

1. explicit-integer-v2 external exporter plus an authority-independent raw
   verifier;
2. canonical C0-to-`WorkloadIR` transducer and independent transduction
   verifier;
3. outcome-free graph/placement fingerprint and deterministic null generator;
4. machine-readable parent-cohort, placement, metric, null, and stop-gate
   freeze;
5. development-only execution and power qualification;
6. held-out structural evaluation; and
7. full production-compiler Fabric Simulator evaluation only after the generic
   backend supports the required branched and congested schedules.

Physical WSE-3 work, if access becomes available, starts from a separately
frozen protocol and may not retroactively calibrate simulator claims.
