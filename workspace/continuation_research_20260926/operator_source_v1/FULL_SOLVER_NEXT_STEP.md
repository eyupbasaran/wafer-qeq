# Conditional path from the two-H operator to a full 3000-row solve

26 September 2026. Local source/evidence review only. No new compiler, simulator,
SSH session, fixture, or solver run was created for this note.

## Recommendation

Finish the prospectively selected natural-arithmetic dense/sparse operator pair
first. A full solve is a plausible next integration, but it is not a small change
to the fixed two-input experiment. Start that integration today only if the
operator qualifies, its measured simulator wall cost permits tens of H calls,
and enough time remains for a new linked-memory gate and terminal audit.

One accepted cold solve would establish that this mapping supports a complete
solve for frame 997. It would not establish scaling, general QEq robustness, a
solver speedup, or publication-level novelty. A paired accepted dense/sparse
solve with a material end-to-end saving would be stronger, still on one matrix.

## Reuse the existing chemistry and recurrence

The controller to adapt is
`continuation_research_20260923/row_owned_1d_baseline_v1/strict_full_progress_source_v1/candidate-v1/source/kernel.csl`.
It has a cold q=0 start, P2 projections, checkpoint/restart logic, and strict
terminal counters. Its prior native run was interrupted before an endpoint;
the source is a starting point, not an already qualified full native solver.

Keep these existing gates:

- At most 200 completed updates, 400 H applications and 8192 logical SUM calls.
- Fresh checkpoint after every 16 updates, a recursive convergence candidate,
  or the update cap. A rejected checkpoint replaces the residual and restarts.
- Online projected relative residual at most 5e-7 and scaled neutrality at most
  2^-24. A clean native online-candidate termination is required.
- Independent endpoint evaluation on the represented H32/chi32 promoted to
  FP64: projected relative residual at most 1e-6, maximum absolute charge error
  at most 1e-6, and scaled neutrality at most 2^-24.
- A cap exit is not reported as native convergence even if an offline quantity
  happens to pass. Preserve the zero-right-hand-side policy.

The existing reference and chemistry thresholds remain host-only. Do not put a
reference solution, old trajectory, q55, or q48 into the solver package.

## Required source and interface changes

| Part | Current qualified-candidate contract | Full-solver adaptation |
|---|---|---|
| Cold inputs | Two predetermined local vectors, six words per PE | Immutable `pilot_input_bits[6]`: chi[3], B[3], with w=B; q starts at zero |
| Ownership | Geometric 40x25, three whole rows per owner | Keep exactly this ownership, CSR order, and sparse descriptors |
| Setup | One setup, then exactly two H entries | One setup, then monotonically numbered H entries up to 400 |
| Operator inputs/outputs | Fixed six-word, two-entry arrays | Three dynamic input/output words per H, or a explicitly versioned larger export; no old fixture loop |
| H scheduling | Automatic q55 then q48 | `pilot_launch_h(mode)` supplies current p or q; completed H calls `pilot_h_done()` instead of unblocking the host |
| Arithmetic mode | Both H entries use Neumaier rows | Explicit logical Hp/Hq mode, bound to epoch and checkpoint state; physical transport remains identical |
| Collective callback | Four-word setup/READY/DONE agreements | Add explicit callback multiplexing for solver scalar reductions and terminal consensus; no overlapping collective or transport ownership |
| State/error audit | Two-H status40/lifecycle4 grammar | New grammar with persistent errors, per-H checks, cumulative started/completed counts and terminal solver counters |
| Timing | Fixed two-H root interval and ten local timestamps | Whole cold-solve root bracket plus clearly scoped per-H/phase accumulators or last-H timestamps; no reuse of fixed indices as a 400-H history |
| Host audit | Exact 6000 fixed output words | All-owner terminal q/r/p/v, scalars, snapshots, immutable chi/B, H status and solver ledger; independent chemistry endpoint audit |

The old `pilot_h_done()` checks a different 16-word operator status and a
three-word agreement ABI. It cannot be copied unchanged into the new 40-word,
four-word operator. Likewise, old per-H initialization must not revalidate and
rebuild the entire static sparse schedule on every call.

Use a fresh ABI and fresh source namespace. Keep the complete all-1000 ELF
initializer replay for CSR/metadata, and the v2 distinction between complete
compiled initialization and only sampled static persistence at runtime.
Per-H input finiteness, owner echoes, sparse epoch/source/length checks, complete
slot coverage and stream-retirement checks remain. No check is removed to make
the full solve finish within the window.

### Exact cold-input provenance

The old `full_audit_v1/audit.py:load_problem()` authenticates the original H32
and the closed `solver-inputs.npz` archive containing chi, B and w. It verifies
B=w bitwise and B>0. Read these original-order arrays and index them with the
new geometric `permutation_new_to_old`; do not reuse the old random-owner
`chi32_permuted` and `B32_permuted` arrays directly. B should remain the frozen
array, not be recomputed under a new rounding convention. Verify the new
permutation inverse and all 3000 input words against those original arrays.
The matrix and transport fixtures themselves need no change.

## Arithmetic choice

For the shortest path after the present operator qualifies, use its existing
natural checked Neumaier row calculation for both Hp and Hq in both transport
arms. This reuses the exact row routine already exercised by the two-H test.
Keep the controller's scalar recurrence arithmetic unchanged during this first
integration; the H test does not qualify a new scalar recurrence.

The prior selective controller uses ordinary forward FP32 Hp and Neumaier Hq.
That is a reasonable later matched variant: expensive compensation is applied
at the true-residual checkpoint while ordinary Hp advances the iteration. The
old host-only, old-permutation screen reported 52 updates, 57 H and 559 logical
SUM calls for both all-Neumaier and selective arithmetic. Naive arithmetic for
both products did not pass its endpoint requirement. These observations do not
predict convergence under the new geometric ordering.

Introducing ordinary Hp now requires a separately named row-mode implementation
and independent per-row oracle/trajectory checks. The current 6000 Neumaier
outputs do not qualify that mode. If full-H wall cost makes selective arithmetic
necessary, freeze it prospectively in both arms and retain Neumaier Hq. Do not
silently switch modes after looking at favorable transport timing.

The geometric permutation changes summation and reduction association. Before
native full-solver work, run one bounded host-only cold control with the actual
new CSR order, new three-row grouping and the modeled native reduction tree.
Report its accepted endpoint/iterations as host evidence only. A host failure
is a reason to inspect the recurrence before spending on a native full solve.

## Memory and code budget

The retained controller explicitly declares these additional per-PE arrays:

| State | Bytes |
|---|---:|
| Immutable chi/B input | 24 |
| Solver status24, exported vectors12, snapshots9, scalars12 | 228 |
| Solver timestamp6 u16 | 12 |
| q/r/p/z/v, three f32 each | 60 |
| Four live recurrence scalars | 16 |
| Three scalar arithmetic scratch words | 12 |
| Clock scratch, three u16 | 6 |
| Explicit array subtotal | 358 |

This is not the linked-memory increment. Add phase/armed/restart fields,
pointers, DSD objects, alignment, emitted controller and division/sqrt code,
stack requirements, and any new bounded instrumentation. Some current fixed
two-H arrays can shrink, but do not assume that their savings offset new code.

The preserved explicit-DSR dense operator compilation has maximum allocated
low-memory end 35,952 B. The older strict full solver (different source, random
ownership and CAP1310) reached 46,048 B. The present gate is 48,128 B, giving
12,176 B over the explicit dense operator and only 2,080 B over that older full
solver. These are two observed builds, not a transferable additive model. The
new natural and sparse linked results must be used when available. Every image
must pass the fresh gate after integration; 358 B of arrays alone does not
establish fit.

Shared DSR use needs review: the controller uses destination DSR2 and source1
DSR3, also used by transport. Scalar updates may start only after both transport
streams and the preceding collective have retired. Retain this sequencing.

The natural dense build subsequently passed compilation and exact initializer
replay. At compute image out_0_0 its text is 12,132 B versus 12,088 B for the
explicit-DSR source, an increase of 44 B. Its data.lo is 120 versus 144 B and BSS
12,732 versus 12,744 B. Joining all 1000 compute images to the initializer audit,
the maximum compute low-memory end is 34,592 B versus 34,576 B; the all-image
maximum of 35,952 B comes from an SDK helper and is unchanged. This is a 16 B
compute-image increase, not a memory saving. Plain CSL can still lower through
DSRs; source brevity and section sizes do not establish an efficiency gain.

## H count, time model and decision boundary

For a clean nonzero solve with K completed updates and C checkpoints:

`Hp = K; Hq = C; H = K+C; logical SUM = 11*K + 9*C + 5.`

The old host case K=52,C=5 gives H=57 and SUM=622 under this strict controller
ledger. The host counts numerical SUMs as 10*K+7*C+4, giving 559. The strict
controller adds K+2*C+1 safety SUM agreements: one initial agreement, one before
each Hp, one before each Hq, and one after checkpoint neutrality arithmetic.
Those extra 63 agreements explain the difference; they are not extra numerical
projections. Do not transplant the host count into native admission rules.
The old 57-H observation is only a workload scenario; the hard cap remains
400 H. Native iterations and the new geometric host result remain unknown.

A useful prospective model is:

`solve cost = one cold setup + K*Hp cost + C*Hq cost + solver scalar reductions + local recurrence + terminal audit/transfer.`

Use native root/local phase intervals only according to their stated timestamp
scope. Use measured simulator wall time separately when deciding whether the
deadline permits a run. Two-H total wall time includes startup, setup, readback
and simulator overhead; multiplying it by 57/2 is a rough scheduling scenario,
not a measured steady-state solve prediction or a bound. The current operator
uses Neumaier for both H calls, so it does not measure ordinary-Hp cost.

As a warning, the prior strict full native run lasted 2068.11 seconds and was
operationally stopped after two completed H callbacks and the third launch.
Its two H callback intervals were 451,744 cycles each. That run provided no
endpoint and no convergence conclusion. Do not extrapolate its partial wall
time into a current natural-code speedup or divide it by two as clean per-H
simulator throughput.

### Practical order

1. Complete exact qualification and matched cost analysis of natural dense and
   sparse two-H operators. Preserve a useful result even if the full solve is
   too expensive today.
2. Run the bounded geometric host cold control; reconcile its recurrence and
   counter ledger with the strict source before compiling an integration.
3. If wall-time margin is credible, adapt the shared controller once for both
   arms, review callback/DSR/lifecycle boundaries, and test malformed epochs,
   cold inputs and terminal ledgers locally.
4. Compile one integrated arm, replay all initializers and prove linked fit.
   Run only with enough reserved time for result retrieval and endpoint audit.
5. If accepted, compile/run the matched second arm under the same arithmetic,
   recurrence and endpoint gates. Otherwise report exactly the one-arm scope.

An accepted solver comparison cannot be inferred from operator output equality.
If only one frame completes today, the honest deliverable is a validated
single-matrix end-to-end demonstration with its limits, not a general or
publishable solver claim.
