# M3 Gate B result: exact exchange in one PCG update

## Result

Gate B passed.  On the exact CHO105 frame-zero problem, the 2-D `mov32`
exchange produced a bitwise-identical one-update PCG state to the frozen-M1
ADD-allreduce control in both matched pairs.  It reduced modeled payload
traffic for the complete update from 512,376 to 291,876 source-counted
word-hops, a 43.0348% reduction.  It did **not** reduce simulator latency:
the exact arm took 47,617 corrected whole-update cycles versus 46,632 for the
control, and 6,909 nested gather cycles versus 5,935.

| Corrected Fabric Simulator envelope | Control | Exact 2-D | Exact minus control |
|---|---:|---:|---:|
| complete one-update diagnostic | 46,632 | 47,617 | +985 (+2.1123%) |
| `gather_p` communication | 5,935 | 6,909 | +974 (+16.4111%) |

Both values repeated exactly in pair A and pair B.  This is a useful negative
result: reducing modeled payload traffic alone did not make the implemented
exchange faster.

## Matched design

The control and exact entrypoints live in the same compiled image.  The mode
is selected before the whole-update start timestamp.  Both arms use the same
15x7 placement, 105-atom input, H2D order, scalar collectives, ELL traversal,
post-gather f32 instruction order, outputs, timestamp code, SDK artifact, and
compiled tree.  Only `gather_p` differs:

- Control: frozen-M1 210-lane zero-filled f32 ADD allreduce.
- Exact: 20-stage row/column allgather-store carrying two owner words with
  `mov32`.

The historical frozen-M1 diagnostic remains a semantic anchor.  Its recorded
46,464 cycles are not the performance denominator because the Gate B image
adds A/B selection and nested timestamp instrumentation.  The proper matched
control is the 46,632-cycle entrypoint in the same Gate B binary.

## Fail-closed correctness gate

Four separate `cs_python` invocations ran one compiled tree:
`pair-a-control`, `pair-a-exact`, `pair-b-control`, and `pair-b-exact`.
Each invocation used an isolated artifact directory.  A separate aggregate
process reloaded all four captures with pickle disabled and repeated the
shape, dtype, status, timing, oracle, and provenance checks.

Within both pairs, the following rank-major arrays were uint32-bitwise equal
between control and exact: `gathered_p`, `x`, `r`, `z`, `p_next`, `Ap`, `q`,
`diagnostics`, `metrics`, `stats`, and `status`.  Pair A and pair B also had
identical scientific manifests within each arm.  The audit covered 26,145 f32
slots and 1,260 u32 slots per arm, including every one of the 22,050 replicated
`gathered_p` slots.  There was no first mismatch.

The device outputs independently passed the ordered-f32 host oracle;
`gathered_p` matched the expected owner-packed vector bitwise, and `z` matched
the reconstructed Jacobi state bitwise.  Diagnostics, replicated stats, and
final phase also matched the historical M1 record bitwise.  The complete
dtype/shape/SHA-256 manifest is in `M3_PCG_ONE_UPDATE_RESULT.json`.

## Traffic arithmetic

The unmodified SDK 2.10 allreduce route carries each payload lane across 735
row-reduce, 315 column-reduce, and 104 broadcast links: 1,154 payload-link
traversals per lane.  The control's two 210-lane vector gathers plus 24 scalar
lanes therefore cost

```text
(210 + 210 + 24) * 1,154 = 512,376 payload word-hops.
```

Gate B replaces only the 210-lane `gather_p`.  The other 234 allreduce lanes
remain, while exact replication of two owner words costs

```text
234 * 1,154 + 2 * 105 * (105 - 1)
= 270,036 + 21,840
= 291,876 payload word-hops.
```

The exact arm saves 220,500 word-hops, so the control carries 1.75546x its
modeled complete-update payload traffic.  For `gather_p` alone, traffic falls
from 242,340 to 21,840 word-hops, a 90.9879% reduction or 11.0962x ratio.

These counts are source/topology-derived payload accounting.  They exclude
headers, control wavelets, completion, queueing, backpressure, task
activations, arithmetic, and teardown.  Their omission is precisely why they
must not be treated as a latency model.

## Timing interpretation

The reported kernel values are cross-PE envelopes after the same clock
reference correction used by the M1 driver.  Every PE satisfied

```text
whole_start <= gather_start <= gather_end <= whole_end.
```

H2D and D2H transfers are outside both corrected envelopes.  In contrast,
the `sim_stats.json` process-level cycle counts were 227,362 and 227,369 for
the two controls and 228,333 and 228,176 for the two exact runs.  Those raw
totals include simulator setup, host interaction, transfer, and idle shutdown,
so they are retained as diagnostics but are not kernel measurements.  Raw
absolute timestamp words are also retained in the captures; cross-invocation
byte equality was not an acceptance requirement.

The +974 gather-cycle difference includes the implemented exact task schedule,
message granularity, and completion behavior.  It is neither network-only
latency nor a pure topology-diameter coefficient.  The fact that the whole
update differs by 985 cycles does not justify assigning the remaining 11
cycles to a particular mechanism.

## Reproducibility record

- Compact result: `M3_PCG_ONE_UPDATE_RESULT.json`, SHA-256
  `6814c2c27839f8c84756c9c29f07077813eccf19acced6d98a6b9afb85673e73`.
- Passing raw aggregate: SHA-256
  `a0cb52e2f9c458e5b5e6b33d8b46e368476804fc13276949b2dfc6110ca36d75`.
- Compiled tree: SHA-256
  `93f18063c7e33af1bfdf454d1712d1ed4d6553999cde4fa336c6e6e660dd5968`.
- SDK 2.10 SIF: SHA-256
  `4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a`.
- Layout / PE / runner / wrapper: SHA-256
  `6638ffe5c62054ac3787815446e976d9ec5e17f5662e44cb78eef6f5b0c902ac`,
  `a0883a298ef941276a8798444299957d509f715fc942d707e919f56a6ba29afc`,
  `a897d7c4cad65a75ee55c0acc8259ddbcb8a917e7c71819b3fb3f59f0bad85c9`,
  and `e3f3fdcd609987509b735f23b67ff91463a37e48482448590a99cd86df9247eb`.
- Dataset payload / source evidence / frame zero: SHA-256
  `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83`,
  `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74`,
  and `7a509f950878c3b703b19c4f951d8c6ba78ba8f881d6c32f2aa577041572f2a2`.

The compact JSON pins every input buffer, supporting source, capture, simulator
log/stat/config, compile log, SDK-hash record, and scientific array manifest.
All four invocations used the same `simconfig.json` hash,
`ac8861b1a0ab97042fb33484d83a4d3ef124877e9bef550a89a5efe1f6da2be3`.

## Claim boundary

This result establishes one narrow statement: for finite CHO105 frame-zero
data on this fixed 15x7 WSE-3 Fabric Simulator image, replacing only the first
PCG update's `gather_p` ADD allreduce with this 2-D `mov32` exchange preserves
the fully audited one-update state bitwise, reduces source-counted payload
word-hops, and is slower in the two corrected simulator timing envelopes.

It does not establish physical WSE-3 performance or speedup, full PCG or QEq
convergence, behavior in later iterations, scaling to other systems or
rectangles, network-only latency, a diameter-only causal effect, or equivalence
of the ADD control for signed zeros, NaNs, infinities, or arbitrary bit
patterns.
