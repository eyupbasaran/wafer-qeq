# Research snapshot, 23 September 2026, about 12:40 UTC

The active deadline remains 19:00 UTC / 22:00 Istanbul. Keep the VM on. Root
owns all transports; compute jobs are serialized. Any `received` ACK must be
followed by shutdown cancellation and a verified false/null timer state.

## Verified results

The complete CHO105 frame-0 ABI5/ABI6 pair remains 3,742,514 versus 3,267,531
resident cycles, 12.6915% fewer. Both endpoints pass. This is one instrumented
Fabric Simulator comparison of established methods, not publication-ready
evidence or physical hardware timing. The nine additional cold host cases pass.

The 3000-row scalar-H subphase diagnostic has closed. Receipt
`f119b7ef3df1bb1bef8f7f862e74d3122fe466065ecd0a4c418d16e1f2528beb` is fully
retrieved and ACKed; shutdown is cancelled. Independent audit
`row_owned_1d_baseline_v1/naive-hp-subphase-final-audit-v3/result.json`, SHA
`9afe1fad7e78c5c223439ed41ee606981631ff994187f1a91c8419281ab1c3d1`, passes the
diagnostic contract. All 3000 output words match the forward-naive oracle.
The stricter numerical checkpoint screen fails and remains recorded. This is
one H application on the retained q55 vector, not a complete solver.

At the slowest local profile span (PE 0,0), the seven intervals are 92,956;
12,642; 90,054; 31,694; 93,151; 116,785; 9,475 cycles, totaling 446,757.
They are CSR/input checks, PRECHECK/READY, fill/insertion, gather,
replica validation, arithmetic and DONE. Arithmetic is 26.14% of that span;
its maximum fraction across PEs is 27.34%. The prospective >=50% arithmetic
criterion therefore fails. Chunk64 native tuning is deprioritized. Vector
fill is a separate, narrow intervention with all checks retained. Its maximum
available phase share is only about 20.16%, so the original 20% whole-operation
target has little headroom. Do not substitute a shorter interval after seeing
the outcome. CSR startup hoisting changes the checking policy and stays separate.

The two method-owned frame-1 warm cases pass the corrected saved audit (no
science rerun): SHA `638913006d1d3c4b91de99af79ebbf46dcf9d71c5ea961d897a1bbafaec47016`.
Projected residual-update needs 35 useful H including its paid initial H;
auxiliary needs 87 including both initial H calls. Cold counts are 55 and116.
Saved auxiliary events map to 46 paired traversals and 115 mathematical SUM
phases. These are host work counts, not native speedups or new chemistry.

## Current operational state

Paired ABI7 component compile-v2 failed in 1.424 seconds at the CSL parser:
`fn source_lane(packed: u16)` uses the reserved keyword `packed`. It never ran
the simulator. Receipt
`e2fdaff5fa4d9dfb1f3bd8263bdc6947ec8f9a1669a413affd74c57dfb15d8a9` was retrieved
and exact ACK/cancel passed, with no live compute. Original candidate and all
failed compile evidence remain intact. The VM is currently idle.

The screen agent is making additive candidate-v2/compiler-v3 with an identifier-
only `packed` to `packed_index` correction. Control agent is updating the
component qualification pin and fixture manifest while retaining exact input
archive bytes. ABI7 qualification-v2 had already corrected an independent
oracle error (terminal IDLE=5, not0); thirteen core and eight outer tests pass.
It was never run natively and is superseded for the new candidate.

Full paired auxiliary ABI8 candidate-v2 is source-frozen with the same name-only
correction, manifest `193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946`.
Kernel `dd9c659be896895f6d02ee65f3aa8e75946b069d27b515be6f32fc3c007d1d94`.
It has not compiled; full-solver work awaits component qualification. Static
memory fit is unknown. A fit failure is a port limitation, not evidence that
the auxiliary formulation is inferior.

Vector-fill source candidate is frozen, manifest
`c5111de19694d375f8fe5c079a6e7875f0bdbac0e29ed627f7fb82a9066e81fd`.
All checks, clocks, arithmetic and matrix data remain unchanged. Native controls
are deferred. It is an engineering optimization, not algorithmic novelty.

## New local falsifier, not run yet

`cho105_full_v1/centering_screen_v1` holds one prospective cold auxiliary test.
It uses known electronegativity gauge centering only in the auxiliary RHS;
the original chi and reference remain the acceptance problem. Three toy/source
tests pass. Independent review precedes plan freeze/run. Promotion requires
original endpoint acceptance and >=10% fewer useful H than the existing113.
The preliminary audit will be explicitly narrower than a complete recurrence
replay. No native prediction is permitted.

## Fair comparison

Compare complete accepted-solve cycles, full traversals, all guarded collectives
and compiled memory. ABI6 has458 total collectives, not just298 pilot SUM calls.
The paired auxiliary saved ledger has327 total collectives conditionally on
its observed host path. This is not a native time prediction. Isolating the
effect of batching also needs a serial auxiliary same-policy control.
