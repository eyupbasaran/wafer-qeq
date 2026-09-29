# Canonical Kahan carry: host qualification and native feasibility

11 September 2026. Local-only continuation after the measured reduction-packing
primitive. No VM connection, compilation, simulator invocation, full checkpoint,
new solver trajectory, or performance measurement occurred in this unit.

## Outcome

The stationary native192 compressed-column blocks can reproduce canonical
complete-row Kahan arithmetic by passing each row's sum and correction through
column blocks in increasing order. One bounded host qualification passed for
the three frozen s, t and q vectors: all **9,216 block-prefix state words** and
**576 final output words** matched independent exact-integer row traversal.

This resolves an arithmetic/data-order feasibility question. It does not qualify
native instruction rounding, asynchronous transport, a complete charge-checkpoint
decision, or full-QEq speedup. The 192-row fixture is a principal arithmetic slice,
not a self-contained chemical system.

## What was checked

- Decoded all 7,180 represented coefficient coordinates and FP32 values from the
  native CSC-like buffers against the preserved coordinate arrays. Compressed row
  indices were mapped through the native row list to dense row offsets.
- Preserved ascending global-column order, positive-zero initial states, separate
  rounding of all five Kahan primitives, and final-sum-only output. Missing entries
  perform no operation; empty blocks preserve both incoming state words.
- Compared all block prefixes, not only final outputs. Nonzero correction states
  occurred at 1,349, 1,146 and 1,126 of 1,536 prefixes for s, t and q respectively.
- Passed nine synthetic test groups, including reversed block order, discarded
  correction, incorrect final sum-plus-correction and compressed-row confusion.
- Used three candidate H applications and three audit-only H applications; zero
  solves. Exact replay observed no subnormal operands or nonzero subnormal results.

The actual qualification ran once under the reviewed 60-second outer bound:
exit 0, one terminated child, 0.5068132 wall / 0.46875 CPU seconds. These host
durations are execution receipts, not comparative performance results.

Evidence: [host result](host/evidence-v1/result.json),
[outer receipt](host/launch-v1/result.json),
[pre-invocation review](ROOT_REVIEW.md), and [final tests](host/tests-v2/result.json).
Source identities were checked again after execution and remained unchanged.

## Same-layout native proposal and its cost

PE (x,y) retains its 24-by-24 stationary matrix block on the 8-by-8 grid. It needs
the 24 q values for its column block, rather than the full 192-entry vector.
An eastward packet carries 24 sums and 24 corrections plus a tag; a westward
packet returns the 24 final sums to the three-output-per-PE ownership layout.

Named payload storage is 96 B for the column vector plus 196 B for a reusable
carry/return buffer, or 292 B per PE. Optional prefix observation adds 192 B.
These are payload subtotals, not total SRAM or compiled-image fit claims.

The proposed horizontal path uses 56 east and 56 west adjacent messages,
4,144 application words including tags. Input transpose, vertical vector
distribution, reset controls, error aggregation and protocol barriers are extra.
Each row band has **eight serial block-compute stages**. This may be expensive;
small payload storage and fewer mathematical reductions do not establish latency.

The design explicitly requires physical vertical reset-send completion before a
common Q_READY boundary and east-send completion before reusing its buffer for a
west receive. Resource assignments are source-level proposals awaiting compilation
and liveness checks. Prior reduction-only ELF sizes cannot establish this port's fit.

See [native design](NATIVE_DESIGN.md) and
[independent structural findings](feasibility/FINDINGS.md).

## Fair collective-phase accounting

The same available-value packing rules were applied to both saved, independently
qualified host controls. Counts below are prospective mathematical SUM phases on
their accepted paths, not observed native calls, wire traffic or a latency model.

| Window | Linear-q phases | Hybrid phases | Linear-q H products | Hybrid H products |
| --- | ---: | ---: | ---: | ---: |
| Bootstrap, frames 997–1000 | 1,743 | 1,290 | 203 | 362 |
| Evaluation, frames 1001–1016 | 6,369 | 3,653 | 745 | 734 |
| Full sequence, frames 997–1016 | 8,112 | 4,943 | 948 | 1,096 |

The full-window tradeoff remains 3,169 fewer prospective SUM phases against 148
additional H products. Ordinary and Kahan H products have different costs.
This is insufficient to choose a faster solver. No native192 cycle figure was
multiplied into these full-water counts.

The ledger reconciles all forty saved projected trajectories and their branch
events. It excludes transport, protocol barriers, error checks, local work and
audit operations. Some available sums cross intermediate numeric guards when
packed; successful-path data dependencies hold, but failure-path work/status
precedence still needs native qualification. Native reassociation can also change
convergence and therefore the observed branch counts. Twelve ledger tests passed.

See [phase ledger](phase_ledger/evidence-v2/LEDGER.md) and its
[source-bound evidence](phase_ledger/evidence-v2/result.json). The earlier v1 is
preserved; v2 clarifies guard semantics without changing the counts.

## Critical assessment and next bounded step

This unit removes a concrete implementation uncertainty. It establishes neither
a new numerical method nor a new speedup. The preceding 28.0552% reduction in an
instrumented three-sum primitive remains a separate simulator measurement.

Next, implement only the ordered-Hq native derivative on the same frozen fixture,
with explicit queue/DSR ownership, completion-driven buffer lifetime, poison/reset
checks and per-block observations. Review the implementation and emitted-resource
gates before one bounded compile/conditional simulator test. Compare all prefix
states and final outputs against the preserved host evidence; record all protocol
costs. Do not proceed directly to a full solver or a larger workload.

Full-checkpoint integration still requires an explicit native contract for the
two charge projections, two gradient projections, final statistics, division,
sqrt and acceptance decision. Global SUM association differs from the host's
NumPy order and requires endpoint requalification. Canonical-row Kahan is the
contract for this comparison, not an established requirement of QEq itself; a
different accumulation method would need a separately specified accuracy test.

Reliable pure-auxiliary comparison, held-out workloads and native accepted-solve
timing remain necessary before claiming a research advantage. No old evidence,
presentation, report or remote file was modified or deleted.

## Evidence identities

- Frozen arrays: `9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18`
- Host result: `f4325724e9425bda3104c72fdfba1f28aa82d72ee826a7aa94f5e3aa62f1668a`
- Outer receipt: `1221ab755fd142724604cca97967dbad72768a8a2c437795e538621b96d284e5`
- All saved states: `7ab4716292a1edba7a75e3102d2418669eb0b9435a0b91aae2f5eafad063df00`
- Phase ledger v2: `a16838b7d023beab09185a57877f2767c91b7e5812c0aaf80251b931ca8bbabb`
