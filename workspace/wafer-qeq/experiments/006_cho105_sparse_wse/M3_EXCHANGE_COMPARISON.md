# M3 exchange-only comparison: traffic is not latency

## Three-arm result

Three communication-only arms were run on the same 15x7 WSE-3-targeted
rectangle.  Every arm received the same exact CHO105 frame-zero `p0=M^-1b`
owner pair, materialized the same frozen-M1 210-slot vector on every PE,
synchronized clocks before timing, and passed uint32-bitwise validation of all
22,050 returned f32 slots.  Each arm was launched twice in a fresh simulator
working directory and reproduced its timestamp exactly.

| Quantity | Frozen-M1 allreduce | Exact 2-D | Exact snake |
|---|---:|---:|---:|
| payload operation | f32 ADD | `mov32` | `mov32` |
| source-counted payload word-hops | 242,340 | 21,840 | 21,840 |
| explicit dependent stages | vendor collective | 20 | 104 |
| timestamped Fabric Simulator cycles | 5,894 | 6,888 | 25,455 |
| cycle ratio versus allreduce | 1.000 | 1.16865 | 4.31880 |
| verified f32 slots per run | 22,050 | 22,050 | 22,050 |

The 2-D schedule removes 220,500 payload word-hops, or 90.988% of the
allreduce control's source-counted payload traffic, but takes 994 more cycles
(16.865% with the control as denominator).  The snake holds payload word-hops
exactly equal to the 2-D arm yet takes 18,567 more cycles:
`25455/6888 = 3.69556`.

These are measured negative speed results for the two exact schedules, not
speedups.  The vendor allreduce is the fastest implemented exchange path in
this fixed gate despite routing 11.096x the modeled payload traffic.

## What the ablation establishes

Payload word-hop count is not a sufficient latency model.  The allreduce/2-D
comparison shows that a large payload reduction need not reduce cycles.  The
equal-payload 2-D/snake comparison then shows that schedule structure can move
latency by nearly 3.7x without changing logical payload traffic.

The latter is deliberately called a **schedule-shape** result, not a pure
diameter coefficient.  In addition to 20 versus 104 dependent stages, the
arms differ in message granularity, task activations, and runtime owner-index
arithmetic.  The payload count omits those costs, along with headers, control
wavelets, queue behavior, backpressure, and teardown.  The no-trace runs do
not assign the 18,567-cycle gap to one mechanism.

The evidence rejects the narrow hypothesis that traffic minimization alone
makes this exact exchange faster.  It does not reject topology-aware exchange:
it says a publishable kernel must jointly optimize payload volume, critical
path, packet granularity, and task overhead.

## Timing and semantic caveats

The timing envelopes are closely matched but not instruction-identical.  The
frozen vendor allreduce performs its own completion timestamp bookkeeping
before invoking the control callback; the control then captures its end time.
The exact arms capture their end times at their final local receive stages.
The ratios are implemented exchange-path simulator latency, not payload-only
network latency.

The allreduce's f32 ADD is also not an arbitrary-bit allgather.  This exact
finite, nonzero CHO105 input remains bitwise unchanged when each owner value is
added to zeros, and the host requires that equality.  Signed zeros, NaNs, and
other exceptional bit patterns are outside this equivalence.  Complete
payload validation, rather than callback status alone, is the fail-closed
correctness gate.

## Reproducibility

- `M3_ALLGATHER_RESULT.json`: SHA-256
  `c9be619fbe73d67472c00b10bab464b80753b3372ce7450421a03817a88f1c31`.
- `M3_ALLREDUCE_CONTROL_RESULT.json`: SHA-256
  `0629b272789dc865fc57a57d7114e1ca0da4cd8e444917d7736b552d27b433a6`.
- `M3_SNAKE_RESULT.json`: SHA-256
  `baaf0c9a6a13b75a2fbc48eefe0621323e3683beb6029857971b2b22cf8364f2`.

The snake's two scientific result files are byte-identical with SHA-256
`07f2a5e045870d02ed735f000d0041c0a8545bbd2428ea3c9abf6baebe185e3d`;
its compiled-tree fingerprint is
`453d38cbb9ac0d0a72aa0a4842d7cb304f7ea3ccca781f6c7f52a604466a8f5a`.

This remains a communication-only Fabric Simulator result for one input and
one fixed rectangle.  It is not physical WSE-3 performance.

## Gate B: matched one-update PCG integration

The accepted 2-D route was next substituted only for `gather_p` in a dual-path
frame-zero, one-update PCG diagnostic. The control and exact paths share one
compiled image, inputs, arithmetic, exported state, and end-to-end timing
boundary; a matched nested timer covers only the gather. Two paired
replications used four fresh Fabric Simulator invocations and were bitwise
identical between arms across all 26,145 f32 and 1,260 u32 returned slots per
arm.

| Quantity | One-update control | One-update exact 2-D | Delta |
|---|---:|---:|---:|
| end-to-end timestamped cycles | 46,632 | 47,617 | +985 (+2.112%) |
| nested `gather_p` cycles | 5,935 | 6,909 | +974 (+16.411%) |
| modeled total communication word-hops | 512,376 | 291,876 | -220,500 (-43.0348%) |

The 994-cycle exchange-only penalty and 985-cycle integrated end-to-end
penalty differ by nine cycles. This close transfer is evidence that the
microbenchmark captured the first-order cost of substituting this route in the
one-update diagnostic; it is not evidence of a speedup, because the exact arm
remains slower. The traffic reduction comes from replacing the 242,340-word-
hop `gather_p` allreduce with the 21,840-word-hop exact route while leaving
270,036 modeled word-hops of other update collectives unchanged.

Gate B covers one frame and exactly one PCG update. It does not measure a full
QEq solve, convergence behavior over later updates, trajectory performance, or
physical WSE-3 hardware. See
[M3_PCG_ONE_UPDATE_RESULT.md](M3_PCG_ONE_UPDATE_RESULT.md) for the frozen
record and full validation contract.

## Gate C: matched full-solve PCG integration

Gate C carried the same `gather_p`-only substitution through the complete
frozen frame-zero solve. The control and exact arms again share one compiled
image and all non-`gather_p` communication and arithmetic. Two counterbalanced
pairs used four fresh Fabric Simulator invocations. The compared final state
and all 43 direction/product traces were uint32-bitwise identical between
arms and across replications; independent ordered sparse reconstruction had
zero maximum `Ap` error, and both arms passed the frozen residual and chemistry
gates.

| Quantity | Full-solve control | Full-solve exact 2-D | Delta |
|---|---:|---:|---:|
| full-solve timestamped cycles | 1,196,301 | 1,237,495 | +41,194 (+3.443%) |
| sum of 43 `gather_p` envelopes | 255,162 | 295,883 | +40,721 (+15.959%) |
| modeled communication word-hops | 13,343,702 | 3,862,202 | -9,481,500 (-71.056%) |

Each control gather envelope was 5,934 cycles and each exact envelope was
6,881 cycles. The complete-solve penalty is close to, but lower than, the
predeclared Gate B extrapolation of 42,355 cycles; that extrapolation was a
prediction, not a pass/fail gate. The matched result reinforces the earlier
negative finding: a large source-counted payload reduction did not yield a
cycle speedup for this implemented exact schedule.

The frozen M1 solve's 1,185,126 cycles are an external historical anchor, not
the matched control, because Gate C adds per-gather trace instrumentation. The
traffic model excludes headers, control, backpressure, task overhead, and
teardown. Gate C covers one CHO105 frame and one frozen solver configuration on
the SDK 2.10 WSE-3 Fabric Simulator; it is not a trajectory result, physical
WSE-3 performance, or a chemistry-general conclusion. See
[M3_PCG_FULL_SOLVE_RESULT.md](M3_PCG_FULL_SOLVE_RESULT.md) for the frozen
record and provenance.

## Gate D: fixed-traffic dual-RHS transfer batching

Gate D separated traffic volume from transfer granularity. One frozen image
provided three full-solve paths: the ADD allreduce control, an exact path that
transferred the two RHS directions separately, and an exact path that batched
them in one planar DSD transfer. Both exact paths model exactly 3,862,202
payload word-hops. Three deterministic Latin-order blocks exercised all three
arms once per block, for nine fresh SDK 2.10 Fabric Simulator invocations.
Every invocation observed exactly 43 `gather_p` events, reproduced the
scientific state bit for bit, and passed the independent chemistry gates.

| Quantity | Control | Split exact | Batched exact | Batched - split |
|---|---:|---:|---:|---:|
| sum of 43 `gather_p` envelopes | 255,162 | 316,480 | 264,837 | -51,643 (-16.317935%) |
| full-solve timestamped cycles | 1,196,215 | 1,258,006 | 1,204,084 | -53,922 (-4.286307%) |
| modeled communication word-hops | 13,343,702 | 3,862,202 | 3,862,202 | 0 |

The primary endpoint is the paired blockwise median of the batched-minus-split
gather sums. The three deterministic blocks all produced the values above, so
that endpoint is -51,643 cycles, or -16.317935% using split as denominator.
The secondary full-solve endpoint is -53,922 cycles (-4.286307%). Relative to
control, batching recovered 51,643 of the split arm's 61,318-cycle gather
deficit (84.221599%) and 53,922 of its 61,791-cycle full-solve deficit
(87.265136%). The batched arm still remained 9,675 gather cycles and 7,869
full-solve cycles slower than control.

Gate D therefore supports a narrow mechanism claim: batching the two DSD
transfers materially reduces implemented-path simulator cycles while holding
the exact-route modeled traffic fixed. It does not establish that the exact
route beats allreduce, and it does not identify one physical cause for the
remaining gap. The result covers fixed CHO105 frame 0 on one 15-by-7 SDK 2.10
Fabric Simulator image. It makes no physical WSE-3, trajectory, rectangle or
system scaling, energy, wall-clock, or chemistry-general claim. See
[M3_DUAL_RHS_BATCHING_RESULT.md](M3_DUAL_RHS_BATCHING_RESULT.md) for the sealed
record and provenance.

## Immediate gates

1. Preregister a scaling/generalization gate before inspecting new timings,
   including primary endpoints, exclusions, rectangle/system sizes, and
   chemically distinct inputs.
2. Preserve the fixed-traffic split-versus-batched contrast while varying DSD
   extent, local ownership, and rectangle geometry.
3. Add sparse on-device phase timestamps or a packet-granularity control to
   attribute the remaining batched-versus-control gap.
4. Carry the selected transfer into a matched multi-frame device trajectory
   only under the preregistered correctness and provenance gates.
