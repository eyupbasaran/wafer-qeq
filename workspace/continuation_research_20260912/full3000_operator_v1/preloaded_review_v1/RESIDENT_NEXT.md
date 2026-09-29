# Smallest resident-PCG experiment after operator qualification

Design only, 12 September 2026. No new CSL, compilation, launch or numerical
result is supplied by this note. Preserve the current compiled-initializer
qualification and the isolated memory-overlay candidate as separate versions.

## Target and observation contract

Implement one cold frame-997 solve on the existing 40x25 mapping. Keep matrix,
q/r/p and recurrence state resident across host observations. Run the complete
iteration on device; the host only records committed observations and sends an
acknowledgement to continue. This is a checkpoint-streamed resident-state solve,
not uninterrupted device latency.

Retain the policy in `full3000_layout_v1/INTEGRATION_DECISIONS.md`: q=+0, a paid
initial checkpoint, at most 200 updates, period-16/recursive-candidate/cap
reasons coalesced into one checkpoint, ordinary Hp, canonical Kahan checkpoint
Hq, fresh-residual restart after a rejected checkpoint, and native first accept.
Keep the two-pass projections and constrained Jacobi recurrence in
`linear_q_v1/candidate/core.py`; native reduction association is separately fixed
to the existing 40x25 common reduction, not to NumPy's order.

Replace only the prospective `[201,3]` checkpoint histories with one immutable
q/Hq pair. Keep the 32-word sharded event slot on each PE: event e is stored by
logical owner e, once, and never overwritten. The existing bound is 804 events
within 1,000 slots. Every H completion and update still gets an event; streaming
does not remove that history. Dump the complete ledger at termination.
Do not add separate pause/resume events: their tokens belong to the checkpoint
record/status. Adding 201 such events would invalidate the existing 804 bound.

At each checkpoint:

1. Project the current q twice, finish its new Kahan Hq and all native/DONE
   handoffs, and compute the prescribed online scalars on device.
2. Freeze `checkpoint_q_bits[3]`, `checkpoint_Hq_bits[3]`, scalar observations,
   ordinal, iteration, H nonce, decision and cumulative counters. An event is
   committed only after the complete pair exists.
3. Use a common commit/error collective before entering `WAIT_ACK` or a terminal
   state. No transfer, collective or arithmetic scratch may remain armed.
4. Host reads the complete 3,000-element q/Hq pair, scalar metadata and commit
   token, then persists them in a fresh raw record. Only a successful complete
   record permits an acknowledgement containing that ordinal and H nonce.
5. Resume validates the exact token and common state before reusing either
   snapshot. A duplicate, skipped or stale acknowledgement fails. Native accept,
   cap and numerical failure are terminal decisions made before the pause; the
   host cannot choose a new tolerance, restart, q or next iteration.

The pair costs 24 B/PE instead of 4,824 B/PE: **4,800 fewer declared history
bytes**, independently of compiler effects. The final sharded event ledger still
costs 128 B/PE. Every earlier decision remains auditable. Transfer failure leaves
an incomplete qualification; it does not authorize replay or reusing a snapshot.

## Six-function control boundary

These are integration interfaces, not six monolithic numerical routines. Small
separately-rounded arithmetic helpers and the existing transport helpers remain.

| Function | Responsibility |
|---|---|
| `solver_start()` (host entry) | Once-only input/matrix admission, cold state, cached projected-chi norm and Jacobi denominator, then initial paid checkpoint |
| `solver_resume()` (host entry) | Check `WAIT_ACK` and committed token; common release; continue the already-selected native transition |
| `h_begin(mode, source, continuation)` | Latch three row-owned input words, increment H nonce, run the existing complete H protocol, prohibit reentry |
| `h_completed()` | Validate/drain native and common DONE; record H event/counters; dispatch the saved solver continuation instead of returning to host |
| `solver_ar_done()` | Dispatch mathematical SUM/projection/precondition/update phases after common reduction teardown; no overlap with H/MP use of shared DSRs |
| `checkpoint_commit_or_finish()` | Commit the exact pair and event, synchronize, close the active timing chunk, then unblock host command stream only at checkpoint/terminal boundaries |

Suggested numerical sequence is the maintained one: twice project p; ordinary
Hp; positive finite pHp check; once project Hp; positive finite pPHp check;
alpha update; twice project r; recursive norm/ratio; checkpoint or constrained
Jacobi/rho/beta transition. Keep every finite/positivity check and zero branch.
Use one shared immutable B array because the checked input requires w=B bitwise.
Do not recompute an unreviewed preconditioner from distributed coefficients.

`protocol.csl` already accepts nonzero 16-bit H epochs; the resident bound 401
fits. The four-call wrapper's `epoch<=4` and fixed `0,1,1,0` predicate must be
replaced by monotonic `1..401` admission and a mode derived from solver state.
This is a new prospective resident gate, not an extension of the old four-call
PASS to arbitrary vectors or a redefinition of earlier failures.

## Concrete storage/code budget

The operator already owns matrix, `row_input_bits[3]`, `x_tx_buf[3]`,
`y_local_buf[3]`, `output_bits[3]`, gathered column, collective packet and all
native/transpose/wrapper control. Keep them initially. Do not alias solver
vectors with live H scratch. The following conservative named additions avoid
assuming that a removed export saves storage:

| New declaration group, per PE | Bytes |
|---|---:|
| `[3]f32` chi, B, q, r, p, z, solver scratch (seven arrays) | 84 |
| `scalar_state[16]u32`: d, den, rho/newrho, alpha/beta, means and continuation scalars | 64 |
| Separate rounded-op `math_work[3]f32` | 12 |
| `solver_status[16]u32`: phase, counters, bounds, commit/ack and terminal state | 64 |
| `checkpoint_q_bits[3]u32`, `checkpoint_Hq_bits[3]u32` | 24 |
| `checkpoint_math_bits[32]u32` | 128 |
| `sharded_event_record[32]u32` | 128 |
| `resume_command[4]u32` | 16 |
| Two aligned 3-word u16 chunk clocks plus four u32 accumulator/guard words | 32 |
| **Named additional allocation** | **552** |

Freeze the exact field ABI before implementing. The checkpoint math slot should
include both q-projection sums/means, both gradient-projection sums/means,
fresh norm-squared/sqrt, cached denominator, eta, charge sum/L1/xi, all-zero
result, recursive-candidate norm/ratio, and branch flags. Raw division operands
can reference already-retained sums and constants; do not silently omit an
operand. Setup events retain the denominator/Jacobi setup observations.

The 552 B sum excludes new pointer/bool/DSD state, linker alignment, compiler
temporaries, math-library code, stack and spills. Check named declarations
against the emitted symbol table; it is not a compiled-fit claim.

Original worst static end is 48,320 B. If the isolated overlay saves exactly its
960 B raw allocation and all other effects were zero, adding this 552 B would
give 47,912 B and 1,240 B static headroom. This is arithmetic only. In particular,
it does **not** budget the resident solver's added machine code. Replace 48,320
with the actually retrieved preloaded/overlay worst end before the next budget.

Current wrapper functions `native_complete`, `join_transpose_phase`,
`begin_transpose_phase` and `barrier_done` occupy 5,636 B in the inspected worst
image. Most of this is required protocol. Replacing them wholesale would remove
necessary transport/error handling; 5,636 B is not recoverable code space.

Safe initial harness changes are narrow: replace fixed four-call admission,
per-H host return and host-supplied input selection with resident continuations.
Move immutable matrix structure/value admission to `solver_start`, retaining
dynamic input/nonce/mode/error checks for every H. A moved scan still consumes
code. Do not count it as a linked saving before measuring it.

Preserve PRECHECK, READY, TRANSPOSE_INIT, all three permutation phase barriers,
DONE, and Kahan Q_READY, plus physical-completion guards and the task-22 external
completion hook. That is seven common invocations per ordinary H and eight per
Kahan H in the current wrapper, before solver mathematics. Keep each native
protocol predicate active before observations can be overwritten; reduce local
failures/counts globally and store their completed result in the H event.
An owner's local status cannot stand in for a whole-grid success verdict.

## Timing, audit and next implementation gate

Define one active chunk from root START/RESUME release to root checkpoint-commit
broadcast. The interval includes solver/H work, paid synchronization, validation
and snapshot stores. Sum checked 48-bit differences across chunks. Record each
root clock pair and guard against wrap/overflow. Report this as instrumented
active-chunk cycles, never pure SpMV or uninterrupted resident-solve latency.
Report complete simulator/session wall time and checkpoint D2H/persistence/wait
durations separately. Existing READY-to-DONE H intervals are nested breakdowns,
not extra terms to add to the active total.

All checkpoint q/Hq pairs and native scalar decisions must pass local independent
audit. Recompute Kahan Hq for the actual saved q; the current chi/probe oracle
does not qualify arbitrary iterative vectors. Retain input/intermediate
finite-normal-or-zero checks; a newly encountered unsupported numerical case is
a failed qualification, not permission to widen tolerance. SDK sqrt/division
bits remain observations, with no invented correct-rounding guarantee.

Final acceptance requires all three unchanged independent H32/chi32 gates:
eta_true<=1e-6, maximum charge error<=1e-6 e, scaled neutrality<=2^-24, using the
equation-checked represented-system reference. Report absolute neutrality
<=1e-10 e separately. Host references never enter the native input package.
Earlier checkpoints and native first accept must remain complete; no claim of
host-bitwise recurrence or host first-crossing equivalence follows.

Next: qualify the isolated overlay, then implement this one resident arm in a
fresh source tree. Review the exact recurrence/event ABI, resource lifetimes and
host acknowledgement failure paths before a bounded compile. Require every ELF
to pass total static memory inspection and account for new math code/stack risk.
If it cannot fit, report that measured obstacle before a runtime launch. A
passing single solve is the next meaningful milestone; only subsequent
accuracy-matched comparative runs can support a speedup claim.
