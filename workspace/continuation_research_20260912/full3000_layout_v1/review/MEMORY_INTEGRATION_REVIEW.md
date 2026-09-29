# Independent paper review: memory and integration decisions

Scope: source and saved JSON inspection only. No matrix arrays, H products,
solver, reference computation, compiler, simulator or network operation was run.
The independently tested structural auditor is frozen separately and unchanged.

## Verdict

The named allocation arithmetic and bounded event proposal are internally
consistent. The prospective endpoint criterion retains the accepted controls'
three independent quality gates. No blocking numerical-policy mismatch was
found. This is not an emitted-memory, transport-liveness, native-arithmetic or
scientific-success qualification; implementation conditions below remain open.

## Allocation arithmetic and source correspondence

Saved entries sum to 13,700 B matrix, 3,432 B stock SpMV/row-scratch, 80 B named
native control, 1,264 B Kahan, 12 B explicit arithmetic, 32 B permutation, 492 B
solver and 36 B named common-allreduce arrays: 19,048 B before observations.
Two separate histories cost `2 * 201 * 3 * 4 = 4,824 B`; the event slot is
`32 * 4 = 128 B`. Thus observations are 4,952 B, named total 24,000 B and
`49,152 - 24,000 = 25,152 B` remains uncompiled. These calculations inspect the
saved allocation list; they do not establish actual compiler allocation.

The global uniform capacities Z=2,165/C=75/R=120 are charged at every PE, not
replaced by each PE's smaller occupancy. The source-aligned matrix and ordinary
buffers include the separate west/east row-TX scratch arrays. B and w are also
counted separately. The common-AR 36 B matches the individually four-byte-aligned
named timestamp, state-sequence, dummy and control arrays, not all imported state.

The old ordered-Hq source reuses one carry buffer for east state and west result
only after east-send physical completion. Accordingly the proposed 241-word
packet can hold the 121-word return without a second packet allocation if the
same lifetime rule is retained. This is not permission for simultaneous reuse.
The 75-word column buffer is consistent with 25 owners of three input words.

The old source still declares correction_north/south/owner, prefix and packet
observation arrays, old arithmetic histories and wrapper arrays. They must be
removed from the fresh implementation, not merely unused at runtime, for this
subtotal to apply. The proposal explicitly says so. Remaining scalar/pointer,
boolean, DSD, imported MP/memcpy/AR state, code, stack, spills and linker alignment
are unknown. A positive remainder is neither a total-memory bound nor a fit pass.

## Event capacity and assurance limits

The bound follows from one initial checkpoint plus at most one checkpoint after
each of 200 updates: checkpoints <=201, H calls <=200+201=401. Coalescing periodic,
recursive-candidate and cap reasons into a single checkpoint is essential.
One setup +401 H-completion +200 update +201 checkpoint-decision +one terminal
event gives 804 records, IDs 0..803. Physical-owner sharding into 1,000 one-record
slots is collision-free for this bound; an explicit ID<1000 check must precede
any write. No modulo wrapping or overwriting is allowed on unexpected events.

The no-routing argument holds only when all PEs share the event ordinal and the
recorded scalar/control fields. Local matrix-product counts, local protocol
failures and local asynchronous phase state are not replicated merely because
the reductions are. Such observations need separately preserved per-PE status
or explicit uniform aggregation before recording. Error termination must converge
on the same single terminal event; it cannot silently let PE event counters diverge.

Each q/Hq pair must have a committed ordinal/iteration/H-nonce and a completed
decision event, with global H completion before commitment. Slots outside the
committed prefix are not evidence. Fix the exact 32-word event ABI before source
freeze and check it retains the promised raw sqrt/div inputs and outputs and paid
counter fields without overlaps. Only committed normal events are covered by the
804 bound; partial work and failures must remain marked incomplete.

This intentionally small record cannot prove every PCG vector recurrence bit or
every internal H packet/prefix. It can support checkpoint/output and paid-work
checks when combined with the actual inputs, q/Hq histories, source and local
status. The decisions document correctly disclaims complete recurrence-bit replay.

## Quality and comparison boundary

The online thresholds remain FP32(5e-7) and FP32(2^-24). Offline qualification is
joint represented-system eta_true<=1e-6, max absolute charge error<=1e-6 e against
the independently equation-checked q_kkt, and scaled neutrality<=2^-24. These
match `linear_q_v1/review/audit_trace.py:true_quality`, including zero-denominator
rules. Candidate absolute neutrality<=1e-10 e remains a separate diagnostic;
the reference's own fixed equation/neutrality gates remain mandatory.

The earlier strict sqrt qualification remains FAIL. A newly specified native
association with independently accepted endpoint accuracy is a different,
prospective question, not a tolerance-based reversal of that result. Ordinary
native Hp and native scalar rounding may change the full trajectory. Preserve
all earlier checkpoint decisions and any disagreement, but do not claim host
first-crossing or bitwise trajectory equivalence from endpoint acceptance.
An online acceptance rejected by the independent gate is a failed endpoint;
no retry or post-result threshold change is implied. The matrix/reference are
the represented H32 system, not an original-H64 solution or force-accuracy claim.

## Reviewed identities

- `host/plan_memory.py`: `caa4eef0fed58ff3c0f9f65bddb2672f8412ce9901dc379216ebe9271a2e0e86`
- `memory-v1/memory.json`: `8de0262164343295dda4ba7d641a1868d2a30fdd42d5c5c8811148a78608b8b1`
- `INTEGRATION_DECISIONS.md`: `316a401eff00345146a9845945d16b4f22edca5fa470d6b77e2305dc95e28a32`
- `numerics_review/RECOMMENDATION.md`: `e9c6809589d24462d5e39ec4b47290bc1df424fb94cc1f1c89695ead0eaee6b6`

Source correspondence was checked against the preserved native_kahan_hq_v2
`kernel.csl`, `hypersparse_spmv/pe.csl` and `third_party/cerebras_allreduce/pe.csl`,
and the preserved linear-q core and independent `true_quality` implementation.
