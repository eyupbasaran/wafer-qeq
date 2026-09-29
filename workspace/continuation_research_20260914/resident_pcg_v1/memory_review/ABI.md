# Two-update resident projected-PCG: memory and timing ABI

Status: design review only, 2026-09-14. No compiler or runtime result is claimed.
Scope: the qualified seed0 full3000 operator, 40 x 25 PEs, three owned rows per
PE, two ordinary H calls, one terminal host return. No checkpoint streaming,
201-entry checkpoint history, sharded event machinery, Kahan call, or overlay.

## Feasibility decision

Proceed to an independently checked implementation and a compile-only gate.
The measured operator maximum static endpoint is 43,616 B, leaving 5,536 B
below 49,152 B. The fixed pilot data proposed below adds 1,740 B before pointer
objects, bool/index temporaries, alignment, compiler-generated state, added code,
and stack. The resulting 3,796 B remainder is arithmetic, not a fit certificate.
The main uncertainty is recurrence, division/square-root and state-machine code.

Preserve existing H, transpose and collective allocations. Neither an exported
symbol removal nor an apparently inactive Kahan array establishes reclaimable
storage. In particular, `row_input_bits`, `x_tx_buf`, `y_local_buf`,
`output_bits`, `collective`, transpose packets, native buffers and their DSRs are
not resident solver scratch. Copy at completed-operation boundaries.

## Fixed numerical and protocol records

All numerical evidence is stored as exact f32 bit patterns, with explicit field
order and little-endian host decoding. Local owner `40*y+x` owns three rows in
the permuted order. The saved permutation maps new indices to original indices;
the independent H audit returns both p and Hp to original order before using
the original matrix. Keep initial chi and B bitwise pinned in the input fixture
and verify their initial and terminal echoes. B is the declared inverse diagonal,
not a tunable replacement matrix.

The two update slots are fixed at k=1 and k=2. There is no wrapping or reuse.
Each H slot commits after all local/native transfers and the existing common
DONE barrier have completed and its validation has run, before any H reset or
solver arithmetic can overwrite H outputs. The q/r slot commits after that
update's prescribed residual projections. On any error, retain completed slots
and the current raw state, mark the unfinished slot invalid, and use the common
drained terminal path. An invalid slot must never be reported as a zero result.

### H record: 105 u32 words per update per PE

Retain the old 180-word H snapshot inventory except the unused ordinary-mode
`q_column_bits[75]` payload. Keep this exact order and bitcast f32 arrays:

| Field | Words |
| --- | ---: |
| run_config; row_input_bits; x_tx_buf; y_local_buf; output_bits | 2 + 3 + 3 + 3 + 3 |
| native_status; body_status; wrapper_status; time_words | 24 + 4 + 12 + 6 |
| cumulative_errors; precheck_result; ready_result; done_result | 1 + 3 + 3 + 3 |
| transpose_status; transpose_init_result; transpose_phase_results; transpose_received | 12 + 3 + 9 + 4 |
| q_ready_result; q_ready_time_words; q_ready_clock_status | 3 + 3 + 1 |
| **Total** | **105** |

`row_input_bits` is the actual twice-projected p used by H; `y_local_buf` is the
unprojected Hp. Preserve both `output_bits` and `y_local_buf` to verify the output
alias. x_tx and the received packet establish row-to-column redistribution.
The Q_READY fields must show the ordinary-mode zero/call-count behavior.

After each ordinary H completes, locally check every one of the 75 retained
`q_column_bits` words against its reset poison. Fold failure into the existing
common error result before committing; retain one poison-check flag for each
call in pilot status. This is a narrower observation than preserving all 75
raw words. The new validator must say so; do not label it the unchanged old H
snapshot validator. The backing array is still present and is not reclaimed.

`qr_after[2][6]u32` holds q1,r1,q2,r2. It adds 48 B/PE. The H records already
hold p1,Hp1,p2,Hp2, so a second copy of those vectors is unnecessary. The cold
q0 is exact zero. r0, projected Hp, constrained-Jacobi z and projection
intermediates may be reconstructed only from pinned inputs, recorded actual
scalar outputs and the frozen explicitly rounded local operation order.
If implementation arithmetic differs from that order, add the needed snapshot
or change the prospective audit before launch; do not relax an observed failure.

### Mathematical reductions and scalar results

The proposed success path has exactly 24 mathematical SUM calls: six setup,
eight first-update core, two intermediate-preconditioner, and eight second-update
core calls. It also has 19 scalar divisions and three square roots. The second
update ends after its residual/norm observation: beta2 and a third direction are
not computed. This exact count depends on the adopted math design and must be
reconciled against the implementation before compilation.

Use `math_sum_local[24]f32` to retain each PE's actual local numerical SUM input,
after its local accumulation and immediately before the collective call. Use
`math_results[46]u32` for the 24 completed global sums, 19 division results and
three square-root results. Freeze a named index table with source operands for
each result in the math specification. Division/sqrt operands can reference
prior immutable slots and exact constants; do not omit an operand merely
because its current live variable has been overwritten. Captured completed
global sums must agree across all 1,000 PEs.

Expected local inputs and global reductions are audited independently, with
the predeclared reduction/error model rather than equality to `numpy.sum`.
Actual p inputs need their own underflow/overflow and gamma117 applicability
checks. Reusing the chi experiment's numerical bound without those checks is
not valid.

Guard/control reductions are separate from the 24 numerical sums. Prefer a
fixed three-word packet `[value, participant_count, error_count]` when the math
and error protocol permits; this preserves the existing width-three collective
allocation and avoids a second collective module. The count field is exactly
1 locally and 1,000 globally. The error lane uses sanitized numerical inputs
and a common branch, never a per-PE early return. Any extra standalone guards
must be declared outside the 24 mathematical-call claim. The adopted source
has three extra ADD controls (admission and two pre-H guards) and one terminal
MAX control. Their completion bits occupy status[15] bits16..19, while bit20
is the optional zero-norm guard. Guard latency is paid within coarse phases
but is not isolated by the 24 SUM clock pairs. No pure-vector cost is inferred.

## Named additive storage budget

This budget deliberately uses ordinary explicit allocations on every PE. A
root-only conditional allocation can be considered later after compiler proof;
none of the savings are assumed here.

| New backing, per PE | Raw bytes |
| --- | ---: |
| chi, B, q, r, p, z, solver scratch: seven `[3]f32` arrays | 84 |
| scalar_live `[16]u32` | 64 |
| separate rounded-op math_work `[3]f32` | 12 |
| pilot_status `[16]u32` | 64 |
| H capture `[2][105]u32` | 840 |
| q/r-after capture `[2][6]u32` | 48 |
| math_sum_local `[24]f32` | 96 |
| math_results `[46]u32` | 184 |
| root math start/end clocks `[24][6]u16` | 288 |
| root coarse boundaries `[9][3]u16` | 54 |
| reusable timestamp temporary `[3]u16` | 6 |
| **Total named additional backing** | **1,740** |

The existing `collective[3]f32` is reused only when its preceding collective or
H/MP resources have fully drained. Existing t0/t1 contain H clocks and are copied
into the H record; no extra H clock backing is counted. The SDK timestamp API
must be able to write directly to an existing three-word slot; if it requires
a new temporary or exported pointer object, account for it separately.

pilot_status must include ABI version, pilot-active flag, solver phase, current
H epoch, H completions, update commits, terminal reason, cumulative errors,
24-bit sum commit mask, 22-bit divide/sqrt commit mask, H commit mask, q/r commit
mask, two poison-check flags, and terminal/clock validity. Freeze the exact
16-word packing with the control design; no dynamic recorder or event queue.
The final binding is `capture_audit.py:STATUS_INDEX`. Status[15] combines nine
coarse-marker completion bits with guard completion bits16..20. Its mask is
common across PEs on success, while actual timestamp words remain root-only;
the full success mask is 0xF01FF. Local masks/poison flags may differ on an
explicit error terminal and must not be treated as complete qualified evidence.

The snapshots alone are 888 KB over 1,000 PEs. All named additions total
1,740,000 raw bytes across the grid before wire widening/compression. A terminal
readback remains substantial on the simulator. Report that host cost separately.

## Clock definitions and additivity

Use only the root PE `(39,24)` for elapsed-cycle comparisons. Store three u16
words per 48-bit timestamp; all nonroot exported timing slots remain zero.
Reject missing, out-of-order, duplicate or wrapped timestamps in this bounded
pilot. No subtraction between clocks on different PEs is needed.

The root records the following monotonically ordered coarse boundaries:

| Boundary | Placement |
| --- | --- |
| T0 | After common pilot admission, immediately before cold setup math |
| T1 | After setup, before first direction's two projections |
| T2 | After first direction projections, immediately before H1 PRECHECK |
| T3 | After H1 DONE validation/capture, before first post-H math |
| T4 | After first update, constrained Jacobi, beta and new p candidate; before its projections |
| T5 | After second direction projections, immediately before H2 PRECHECK |
| T6 | After H2 DONE validation/capture, before second post-H math |
| T7 | After second residual/norm and q/r capture, before terminal collective |
| T8 | After common terminal validation, immediately before command-stream unblock |

Adjacent differences partition the observed root timeline exactly. In
particular, setup=T1-T0, update1=T4-T1, update2=T7-T4, terminal=T8-T7, and
their sum is T8-T0. Update1 includes preparing the next direction; update2 does
not compute beta2. Their costs therefore have deliberately different endpoints
and must not be presented as repeated samples of one identical iteration.

H1 coarse cost=T3-T2 and H2 coarse cost=T6-T5 include PRECHECK, the complete
operator wrapper and snapshot work. Each saved legacy H interval remains
READY-before-broadcast to DONE-before-broadcast. The latter is nested inside
the former and excludes some control/completion work. Report it as a diagnostic
against the prior 249,380-cycle observation, not an additive sibling or a pure
SpMV/kernel time. Changed outer instrumentation can also perturb it.

For each mathematical SUM, record root start immediately before invoking the
collective, after local operand preparation, and end at the beginning of its
completed callback, after collective teardown and before scalar/vector update
work. The 24 root intervals are serial and nonoverlapping. Their sum is the
root-observed mathematical-reduction occupancy, including arrival skew,
scheduling and callback latency. It is not bare fabric time. Group intervals
only within the containing coarse phase, and verify containment mechanically.
Coarse phase duration minus its contained mathematical intervals is a labeled
remainder including local arithmetic, projections, scalar sqrt/divide,
control, instrumentation and waiting. It is not pure vector arithmetic.

Do not add (a) H legacy intervals to their enclosing coarse intervals,
(b) math durations to enclosing whole-update durations, (c) per-phase maxima
selected from different PEs, or (d) device cycles to host seconds. If local-only
vector or per-PE timing is later required, add separate explicitly nested slots;
the present ABI does not isolate those quantities.

Host clocks separately record simulator load/start, launch-to-terminal-return,
terminal readbacks, stop and the complete session wall interval. Source capture,
compilation and transport are separate again. Simulator host seconds neither
predict physical chip seconds nor justify linear 200-update extrapolation.

## Candidate compile gate

Before runtime, a fresh compile-only operation must preserve and inspect all
1,000 linked compute images. Match logical owners using exact matrix payloads,
not filename order. Require unchanged seed0 coefficients, row/column ownership,
all nine initializer arrays and padding, and an explained inventory of every
new allocation/export. Report `.text`, `.data.lo`, `.data`, `.bss`, task-table,
PT_LOAD endpoint and alignment changes by owner. Inspect potential duplicated
constant arrays; complete-pattern absence is not proof against encoded copies.

Hard failure: any missing image, unknown payload, misplaced/overlapping symbol,
unexplained allocation, compiler memory error, or static endpoint above 49,152 B.
For this prospective pilot, require at least 1,024 B measured static remainder
on every PE (max endpoint <=48,128 B). This is an explicit engineering reserve,
not an SDK-guaranteed stack bound. Its exact value must be agreed before the
candidate compile and may not be lowered in response to a failing result.

Return `PASS_STATIC_PILOT_LAYOUT` only after those checks. If compiler metadata
or call-graph analysis supplies a stack/spill bound, include it and reject any
overlap with static storage. If no bound is available, label runtime memory fit
unproven; a separately bounded two-update simulator pilot is the next evidence,
not a retroactive static-fit certificate. No dynamic allocation, recursion,
second collective module, checkpoint buffers or overlay enters this candidate
without a fresh design/budget review.

Before a full3000 runtime, locally test snapshot indexing/commit masks, scalar
slot completeness, wrong-epoch and overflow rejection, callback ordering,
timestamp containment/additivity, and partial-evidence behavior. Source review
must establish at most two H calls and one terminal unblock. Runtime success
requires both H numerical audits, recurrence checks, complete protocol/terminal
receipts and independent memory/input identity checks. It establishes two
resident updates; convergence and full-QEq acceleration remain unmeasured.

## Evidence used

- `continuation_research_20260912/full3000_operator_v1/resident_pilot_plan_v1/DECISION.md`
- `continuation_research_20260912/full3000_operator_v1/preloaded_review_v1/PERMUTATION_MEASURED_MEMORY_V1.md`
- `continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/source/kernel.csl`
- `continuation_research_20260912/full3000_operator_v1/permutation_known_answer_v1/protocol_validation.py`
- `continuation_research_20260912/full3000_operator_v1/preloaded_review_v1/RESIDENT_NEXT.md`
- Current independent math/protocol design coordination: fixed 24-SUM,
  19-division, three-sqrt success path; ordinary epochs 1 and 2.
