# Prospective matrix-worker / scalar-coordinator boundary

## Decision

**No-go for a compile or full-solve launch on the present evidence.** The split has a concrete, closed successful-path contract, but its worst-worker extension has only **1,416 bytes left for all code, descriptors, alignment and spills** after disjoint data. The storage floor alone does not prove that a carefully rewritten implementation is impossible. It does rule out presenting the coordinator idea as an established fit or a small safe change.

This is local source and actual-ELF accounting. No candidate, compilation, SDK call, simulator, solver or remote operation was run. `contract.json` records the proposed interface; `check_requirements.py` verifies pinned declarations, phase coverage and actual old allocations. The one bounded accounting capture passed in 0.119 seconds.

The next engineering decision is explicit: either allocate a sufficiently long window to qualify and execute the existing fitted dense full solver, or undertake a new operator/observation/control architecture with a new ABI. Another helper annotation, dead-branch removal or geometry-only compile is not supported by this analysis.

## Preserved mathematics and ownership

The same 3,000 rows stay on the same 40-by-25 matrix workers, three vector entries per PE. H, chi, B, input order, physical-mode-0 parallel-Neumaier Hp and Hq, local left-associated three-term sums, checked FP32 operations, two-pass projections, checkpoint period 16, caps and numerical gates are unchanged. The cold input is chi/B only and q is zero internally. The coordinator never receives q, an oracle or a supplied checkpoint.

Each worker retains q/r/p/z/v, immutable chi/B and all required endpoint/first-H/last-H observations. A separate matrix-free coordinator owns den/d/rho/alpha, scalar division/sqrt, phase decisions and mirrored counters. It is excluded from mathematical reductions: their participant count remains 1,000 and their existing association is preserved.

One adjacent active coordinator is a logical resource requirement. A rectangular 40-by-26 placement could reserve 1,040 positions, including 39 non-matrix positions; one extra active PE does not automatically mean only one extra reserved PE. Its routes, fabric extent, memcpy endpoints and imports would need a new layout review.

## Packet and closed worker instruction set

Both packets consist of opaque u32 words, never floating ADD operands. The request is eight words (32 B): sequence, completed phase, completed H epoch, update count, and the three completed collective words, followed by kind (SUM or terminal MAX). The reply is twelve words (48 B): the same sequence/phase/epoch echoes, closed instruction descriptor, next phase, two scalar bit patterns, status flags, logical division delta, logical sqrt delta, scalar-error delta, and two last-scalar destination indices. `contract.json` fixes their order.

The proposed descriptor uses opcode bits 0..3, target bits 4..6, reduction bits 7..10, and opcode-specific modifier bits 11..12; remaining bits must be zero. Enum ordinals are their order in `contract.json`; reduction 15 means none. Targets are NONE/R/P/Q/V. Modifiers have only the following meanings: PROJECT may negate its result or copy-negate V into R; UPDATE_P selects exact restart copy; LAUNCH_H selects logical Hp/Hq. All other opcode/modifier pairs are rejected. No arbitrary address, array length, stride, expression or branch enters the packet.

| Opcode | Exact local work before its selected next reduction |
|---|---|
| NOP | No vector update. Apply only the explicitly permitted status/scalar writes. |
| PROJECT | For j=0,1,2, target[j] = checked_sub(target[j], mean). Optional postaction is fixed by the completed phase. |
| COPY_B | z[j] = original B[j]. |
| PRECONDITION | z[j] = checked_mul(B[j], r[j]); restart state is supplied to the later UPDATE_P. |
| CONSTRAIN_Z | z[j] = checked_sub(z[j], checked_mul(B[j], c)). |
| UPDATE_P | Restart: p[j]=z[j] by copy. Otherwise p[j]=checked_add(z[j], checked_mul(beta,p[j])). |
| UPDATE_QR | q[j]=checked_add(q[j],checked_mul(alpha,p[j])); then r[j]=checked_sub(r[j],checked_mul(alpha,v[j])). |
| SNAP_CHECKPOINT | Save pre-P2 q, exact trigger and update index; set checkpoint pending. |
| LAUNCH_H | Copy the selected original local operand into row_input_bits; execute one existing authenticated H epoch, physical mode 0. |
| CHECK_ZERO | Check fixed R or Q entries. NONZERO_R produces one local 0/1 flag; the Q check records local error without changing q. |
| FINISH | Preserve terminal vectors and reason; start the original three-word terminal MAX. |
| RELEASE | After terminal MAX and command-broadcast completion, record terminal state/timestamp and unblock the stream once. |

The twelve reduction selectors are ZERO, SUM_R, DOT_RR, SUM_B, SUM_Z, DOT_RZ, SUM_P, DOT_PV, SUM_V, SUM_Q, L1_Q and NONZERO_R. They retain the original checked expression order. FINAL MAX is not an ADD selector. A fixed cold INIT entry initializes the vectors and starts phase 100; it is not another wire opcode.

Status flags are also closed: increment K; set zero-RHS; set checkpoint pending with a four-bit original trigger and current K; clear pending/increment C; increment restart; select terminal reason 1..4; and mark RELEASE. Only the phase-table combinations below are valid. No arbitrary status-word write is allowed. SUM/H start and completion counters are worker-owned events, not coordinator assignments. Division/sqrt deltas describe the original logical scalar operations and are applied to every worker's census; one physical coordinator operation is not reported as 1,000 independent physical operations.

Reply word 11 contains two four-bit destination indices 0..11 or 15 (no write); the other 24 bits are zero. It writes word 5/6 only to those destinations. This preserves the original last-write scalar observations, including beta remaining untouched on a restart. Every valid packet is checked against the completed phase, allowed transition, next phase and current epoch before executing local work. Such checks are requirements, not implemented or measured code.

## Source-exact successful phase schedule

T is the completed reduction's first word. The other words must still indicate exactly 1,000 participants and zero errors. The coordinator uses the same checked FP32 operations as the original source; means are T/3000. Invalid scalar conditions take the original error/terminal path, not a substitute numerical method.

| Completed phase | Coordinator scalar/decision | Worker command and next collective |
|---|---|---|
| 100 | Initial consensus | NOP; SUM_R at 0 |
| 0 | mean=T/3000 | PROJECT R; SUM_R at 1 |
| 1 | mean=T/3000 | PROJECT R, then bit-negate R; DOT_RR at 2 |
| 2 | Require T>=0; den=sqrt(T); mark zero-RHS if den=0 | COPY_B; SUM_B at 3 |
| 3 | Require T>0; d=T | Normal: PRECONDITION(restart); SUM_Z at 4. Zero-RHS: NONZERO_R at 27 |
| 4 | c=T/d | CONSTRAIN_Z; DOT_RZ at 5 |
| 5 | Require T>0; beta=T/oldrho only if not restarting; rho=T | UPDATE_P; SUM_P at 6 |
| 6 | mean=T/3000 | PROJECT P; SUM_P at 7 |
| 7 | mean=T/3000 | PROJECT P; ZERO at 30 |
| 30 | H cap/epoch checks | LAUNCH_H(P). Its completed callback forms DOT_PV at 8 |
| 8 | Capture raw p.v; require T>0 | NOP; SUM_V at 9 |
| 9 | mean=T/3000 | PROJECT V; DOT_PV at 10 |
| 10 | Capture denominator; require T>0; alpha=rho/T | UPDATE_QR; SUM_R at 11 |
| 11 | mean=T/3000 | PROJECT R; SUM_R at 12 |
| 12 | mean=T/3000 | PROJECT R; increment K; DOT_RR at 13 |
| 13 | eta=sqrt(T)/den; check cap; original period/tolerance/cap trigger | Trigger: SNAP_CHECKPOINT; SUM_Q at 20. Otherwise PRECONDITION(no restart); SUM_Z at 4 |
| 20 | mean=T/3000 | PROJECT Q; SUM_Q at 21 |
| 21 | mean=T/3000 | PROJECT Q; ZERO at 31 |
| 31 | H cap/epoch checks | LAUNCH_H(post-P2 Q). Callback forms V=checked_add(raw Hq,chi), SUM_V at 22 |
| 22 | mean=T/3000 | PROJECT V; SUM_V at 23 |
| 23 | mean=T/3000 | PROJECT V, then R=bit-negate(V); DOT_RR at 24 |
| 24 | norm=sqrt(T); eta=norm if den=0, otherwise norm/den | NOP; SUM_Q at 25 |
| 25 | Capture qsum=T | NOP; exact left-associated L1_Q at 26 |
| 26 | Require T>=0 and pending; L1=T; xi=0 if L1=0, otherwise abs(qsum)/L1 | If L1=0 CHECK_ZERO Q; in both cases ZERO at 28 |
| 27 | Require T=0 on zero-RHS path | SNAP_CHECKPOINT(trigger 8); SUM_Q at 20 |
| 28 | Increment C, clear pending. Original eta/xi, zero-RHS and cap branches | FINISH(1/4/2), or increment restart and PRECONDITION(restart); SUM_Z at 4 |
| 101 | Validate terminal MAX's reason agreement and error flag | RELEASE after the raw command broadcast completes |

Every scalar capture follows its original last write: den->0, d->1, rho->2, phase-13 eta->3, true eta->4, qsum->5, L1->6, xi->7, raw p.v->8, constrained coefficient->9, alpha->10, beta->11. The original projection captures overwrite those slots as before: phase 6->10, 7->11, 22->3 and 23->8; phase 10 captures its denominator in slot 9. There are at most two scalar captures per phase, so the two scalar words suffice without an extra packet.

The H-completed worker callback remains a fixed local continuation: validate exact epoch/operator/transpose census and canonical operand, preserve first Hp/first P or last Hq, then launch the original next SUM. Last Hq uses the actual post-P2 Q operand, never the pre-P2 checkpoint snapshot. H itself needs no additional coordinator round trip beyond the phase-30/31 command.

## Callback and buffer lifetimes

The existing collective's before-root-broadcast hook is synchronous: the call returns directly into `broadcast_to_all`. It cannot await a coordinator response, recursively start a collective, or replace the current tensor while an asynchronous operation holds it.

The conservative boundary is therefore **after original collective STATE_DONE**, including its teardown. All workers enter command-wait. The compute root snapshots the three result words, sends the request to the coordinator, receives the reply, then participates in a separate raw twelve-word broadcast. After that broadcast reaches STATE_DONE, workers validate the packet and perform exactly one local instruction followed by the selected original SUM/H/MAX. The existing broadcast copies with `@mov32`; no packet bits travel through floating arithmetic. The source documents a BCAST/DONE sequence but has no public broadcast-only entry point, so that entry and its completion dispatch would have to be implemented and reviewed.

The broadcast-only entry must preserve existing route setup, data backpressure and teardown behavior when nonroot tiles reach DONE at different times. The old external-completion hook currently distinguishes transpose traffic; a new explicit coordinator-send/receive wait state is required. Reusing its task without that dispatch can fall through into a stale collective callback. Completion is a prerequisite for buffer reuse, not a delay estimate.

Existing message passing uses bank 14, input queue 2, output queue 7, with MP completion task 22 and four-word transpose packets. The proposed 8/12-word mailboxes are separately budgeted. No claim is made that an unreviewed message-passing invocation supports a new payload/partner layout automatically. Existing SpMV and transpose must be inactive throughout the scalar handshake. Collective DSR 1 and existing message-passing resources are only candidates for temporal reuse after proven DONE; no extra resource or code cost is assumed to be zero.

There is one outstanding command. Request storage remains live through send completion; root reply storage through receive and broadcast completion; nonroot reply storage through broadcast completion and instruction consumption. q/p/r/chi/B retain their solver lifetimes. The first-P/Hp and last-checkpoint observations persist until terminal retrieval. A new malformed packet cannot launch H or a competing collective. If transport corruption makes peers disagree about the next schedule, bounded failure is safer than a one-PE early return disguised as a clean terminal. Full failure-protocol qualification remains future work.

Scalar errors on the coordinator are propagated as an explicit saturating delta to worker logical errors before the next original consensus, preserving the original all-worker scalar-error participation on this path. Existing worker arithmetic errors remain local and are aggregated by the original three-word consensus. This design does not certify arbitrary injected faults or compiler arithmetic equivalence.

## Actual worst-worker budget

The pinned worst standalone compensated 3,000-row image is `bin/out_519_0.elf`, actual endpoint 46,272 B. The unchanged limit is 48,128 B, leaving 1,856 B. Its existing 7,268-byte `barrier_done` already contains operator bridge work and is not removable solver code. Do not subtract it from the baseline.

| Disjoint additions to that actual operator | Bytes |
|---|---:|
| Original chi/B input | 24 |
| Original 24-word solver status | 96 |
| Terminal vectors / first-last snapshots / scalar observations | 48 + 48 + 48 |
| Six u16 timing words | 12 |
| q/r/p/z/v, three FP32 values each | 60 |
| Reply + four control words | 48 + 16 |
| Root request + three-u16 root clock | 32 + 6 |
| Raw root total / four-byte-rounded total | **438 / 440** |
| Remaining for all code, descriptors, other alignment and spills | **1,416** |

The nonroot raw addition is 400 B. The worst-root budget conservatively overlays all additions on the worst observed worker; it does not assume the present reduction root happens to have a larger margin. The numbers are source-exact fixed-array requirements for this uncompressed design, not a complete storage lower bound for every possible implementation. Pointers, descriptors, function code, stack changes and alignment beyond the stated roundup are still unmeasured.

No previous noinline saving, discarded error path, reduced reserve or lifetime overlap is credited. The existing two-H harness has exactly **712 B** of actual linked history arrays, independently identified by symbol address/size. They are live until that harness's terminal readback. Replacing that old two-H observation contract with a full-solve observation ABI could deliberately remove them, but this is an explicit producer/consumer contract change, not proven scratch reuse. It requires removal of every old writer and two-H indexing assumption and equivalent new proof. No such credit is included above.

Other tempting aliases also receive zero credit: z/v are partly alternating but terminal/failure behavior matters; command/terminal-vector buffers need release completion and retained packet evidence; p/q cannot alias transposed or canonicalized input storage; first-H and poison observations cannot be silently reused as scratch. Saving a few bytes is not evidence that the full checked worker dispatcher fits.

## Coordinator budget and communication cost

The coordinator's declared data is **304 B raw**: original status/scalars/live/division scratch/clock/timing arrays 190 B, phase/armed/restart 6 B, request 32 B, reply 48 B, control 16 B and collective snapshot 12 B. It has no matrix or local SpMV vectors. Its phase code, message-passing/router imports, task table, exports, descriptors, stack and alignment remain unmeasured. The historical 1,024-byte task table is an anchor, not a certified new allocation. A fresh coordinator must independently fit the same reserved endpoint and stack policy; a nearly empty data budget does not prove code fit.

For a clean nonzero path with K updates and C true-Hq checks, the existing solver has S=11K+9C+5 mathematical SUMs, H=K+C, and one terminal MAX. The conservative design adds **S+1 request/reply pairs and S+1 raw twelve-word broadcasts**. It leaves the operator's existing 2+6H bridge collectives in place. It does not add another floating ADD in this specification; transport/router control traffic is additional and has not been measured.

Using K=48 and C=3 only as a count example, S=560: 561 added pairs and broadcasts. If the coordinator is one hop from the root, request/reply payload adds 11,220 word-hops. A 1,000-worker spanning broadcast tree adds 561*12*999 = **6,725,268 payload word-hops**, excluding headers, teardown, waits, task scheduling and any implementation-specific readiness protocol. The zero-RHS path has a different phase ledger and must use its actual counts. These are traffic counts, not cycle predictions.

The final RELEASE happens after the old terminal MAX boundary. A future comparison must charge it and use matched start/end definitions for both control and split program. Comparing the new shorter old-boundary timestamp against the accepted ABI29 number would omit work. Extra handshakes also make this a capacity architecture experiment, not an assumed performance improvement.

## What would change this decision

1. A reviewed compact worker continuation with a closed allocation/code budget, preferably with an explicit full-solve observation ABI rather than accidental two-H leftovers. Keep all numerical and fault observations required by that ABI.
2. A future compile-only capacity experiment covering a worst-case real matrix worker, the special root and the coordinator, followed by all-PE actual ELFs if the probes fit. No probe alone admits runtime or demonstrates global routing/lifetime safety.
3. A matched protocol/numerical/timing qualification and a separately adequate simulator window. The existing measured two-H wall time still makes a few-hour complete 3,000-row promise unjustified.

Until those gates are met, the already fitted dense full solver with a longer authorized window is the concrete full-size option. A coordinator rewrite is a plausible capacity research direction with substantial implementation and communication costs, and no established novelty or performance result.
