# Stopping-policy sensitivity: all four cases satisfy the endpoint gates

All four fresh, zero-start host cases returned an online candidate and passed
the unchanged independent endpoint tests. Therefore these results do not support
a claim that compensation is necessary to satisfy our residual/charge criteria.
They do support a smaller, conditional observation: the compensated checkpoint
models needed less solver work in this frame under this stopping policy.

| Checkpoint arithmetic and owner interleave | Updates / ordinary Hp | Checkpoint Hq | Total H | Restarts | Logical scalar SUMs | True projected residual | Max charge error |
|---|---:|---:|---:|---:|---:|---:|---:|
| Naive, east then west | 58 | 9 | 67 | 8 | 531 | 7.154875e-7 | 7.871665e-7 |
| Naive, west then east | 63 | 11 | 74 | 10 | 585 | 7.145474e-7 | 6.303396e-7 |
| Neumaier, east then west | 47 | 4 | 51 | 3 | 408 | 7.966001e-7 | 7.583825e-7 |
| Neumaier, west then east | 47 | 4 | 51 | 3 | 408 | 7.966001e-7 | 7.583825e-7 |

All scaled-neutrality values are below 2^-24 (largest 1.140420e-8).
The online tolerance is separately frozen at FP32(1e-6), versus FP32(5e-7) in
the original experiments. Offline true residual and maximum charge error remain
1e-6; scaled neutrality remains 2^-24. The tolerance changes both checkpoint
triggers and online acceptance, so these are new runs, not reclassified old
traces. No result here qualifies a run under the original online policy.

Relative to naive east-then-west, compensation saved 11 ordinary Hp, 5 checkpoint
Hq and 123 logical SUMs: 16 fewer H products (23.88%) and 23.16% fewer SUMs.
Relative to naive west-then-east, it saved 16 ordinary Hp, 7 checkpoint Hq and
177 SUMs: 23 fewer H products (31.08%) and 30.26% fewer SUMs. The compensated
interleaves have equal reported work and endpoint metrics; this comparison alone
does not establish schedule-independent behavior on a device. The naive residuals
are smaller than the compensated residuals, and all satisfy the same gates.

## Conditional cost interpretation

These are work counts, not speedups. A checkpoint-only symbolic model can make
the unresolved tradeoff explicit. Let P be the common ordinary Hp cost, O the
naive checkpoint Hq cost, C the compensated checkpoint Hq cost, and S one logical
SUM cost. Ignoring vector/control costs, the compensated path costs
47P + 4C + 408S. The two naive paths cost 58P + 9O + 531S and
63P + 11O + 585S. Compensation breaks even only if:

- East-then-west comparison: 4C < 11P + 9O + 123S.
- West-then-east comparison: 4C < 16P + 11O + 177S.

For illustration only, if P=O and S=0 these bounds are C/O < 5 and < 6.75.
Those assumptions are not measured. Logical SUMs are not necessarily equal-cost
device phases, costs may depend on state, and vector/control work is omitted.
The native operator experiments that compensate every H product cannot be
substituted into this checkpoint-only host cost model as a measured speedup.

## Evidence and limits

The independent saved auditor reports all four outcomes and conditionally replays
their FP32 vector/scalar recurrence from saved Hp/Hq. It checks unchanged FP64
represented-H endpoints against the retained reference, but does not independently
recompute every H product or claim a full floating-point replay. This is one
frame and two prescribed owner interleaves, with P1 inner projections and ordinary
CSR Krylov products. It is not the upcoming native P2/full-row-compensated solver.

Read-only review additionally checked each recorded one-process, one-attempt,
cleanly terminated capture, its saved vector SHA, and the literal counter formula
8*updates + 4 + 7*checkpoints. No case was rerun or omitted for this review.

- Plan SHA: `2be8a1020ce14e992db0b53785e98fa88ee3b317f82dfaef22e4063771321a33`
- `audit-result-v1.json` SHA: `bee6ff638974922c2047c284ea787cdcf2ff9f20cbb94b414fa4cdbda58fb943`
- Audit capture result SHA: `97eb57635622af0a48a6ae10910ceda9d2858d860c81d9509db5649aae616add`

The next useful comparison is accepted solver cost under explicitly matched
stopping, arithmetic and projection policies. The original conservative-policy
failures remain valid observations of that policy; they do not establish a
general necessity for compensated arithmetic at the stated offline criteria.
