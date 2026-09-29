# Independent critique: ordinary Hp, accurate checkpoint Hq

28 September 2026. Local source-and-record review only. No candidate edits,
host solve, compiler, simulator or remote operation were performed for this
review. The reviewed plan is `../selective_accumulation_v1/PLAN.md`, SHA-256
`b57c62e50d049af9f0b80ada283f6b599d5f156db9d086361fb728f37abcf74d`.

## Decision

Conditional GO for a bounded paired implementation experiment. The plan can
preserve the complete cold controller's input, communication topology, stopping
requirements and timing boundaries. It changes the finite-precision operator
used for search directions, so identical convergence, iterate bits or iteration
counts cannot be promised. There is no measured gain yet.

The most likely source of a lost gain is additional solver work near the
stopping threshold, followed by selector/code-layout overhead. It would be
unjustified to assign a probability from the available runs. Accurate Hq checks
protect final acceptance; they do not guarantee that ordinary Hp remains equally
efficient or avoids a nonpositive denominator/error exit.

## Source compatibility

The two physical modes in the current native module are different protocols:
mode zero is the SDK train/reduction path; mode one is ordered Kahan with a
gather and carry. The proposal correctly keeps physical mode zero for both
logical purposes. Logical Hp/Hq is already recorded in `pilot_status[22]` and
can select arithmetic independently. There must be no new host-uploaded policy
or vector, no extra launch, and no host q or residual feedback.

The existing controller handles true Hq through `pilot_launch_h(1)`, including
the startup zero-RHS path. Arithmetic selection must use that logical purpose,
not epoch parity, a presumed Hp:Hq ratio, or the presence of an earlier Hp.
Every real checkpoint remains compensated with unchanged P2 projection,
restart, online tolerance, independent endpoint gates and update/H limits.

Changing values and their rounding can change subsequent message timing. The
defensible communication claim is unchanged schedules, messages, payload widths,
ownership and transport resources for a given H call. It is not identical cycle
timing or identical payload bits.

## All arithmetic regions must be switched coherently

| Region | Ordinary Hp | Accurate Hq | Required preservation |
|---|---|---|---|
| North and south nonzero accumulation | Original SDK-style multiply/update | Existing Neumaier operations | Same matrix traversal and bounds |
| North/south merge | `sN+sS` | Existing `(sN,cN,sS,cS)` merge | Same row ownership and transport ordering |
| Locally owned merged partial | Ordinary add | Owner compensation | Same destination entry |
| West and east arriving owner partials | Ordinary add in both directions | Owner compensation in both directions | Same receive/buffer-lifetime logic |
| Final owner result | No correction or extra `+0` | Add owner correction once | Same once-only completion checks |
| Epoch reset | Clear correction and output state | Clear correction and output state | Unconditional, complete reset in both policies |

The plan covers these regions. A policy switch only inside `compensated_add`
would not restore the original ordinary merge/finalization and would retain
unnecessary work. Conversely, entire communication tasks are shared and must
not be removed. Correction buffers are still required by Hq, so this variant
does not deliver a correction-storage saving.

## Concrete implementation cautions

1. **Latch and error propagation.** Bind selector, epoch and purpose before
   tasks can start, and keep them immutable until completion. Validate the
   binding through an existing pre-traffic collective error path if possible.
   A new one-PE early return while other PEs enter native traffic can cause a
   timeout. Do not add a new collective to repair this without revisiting the
   matching contract. An error must prevent acceptance and must not silently
   switch the numerical policy.
2. **Cumulative census versus per-epoch reset.** The new policy counters should
   survive `reset_hq`/`zero_out_flags_and_data`; only the appropriate per-epoch
   state is reset. Exercise accurate-to-ordinary, ordinary-to-accurate and both
   repeated modes with poisoned corrections. Test a zero-Hp true-Hq entry as
   well, even though this frozen CHO105 input has a nonzero right-hand side.
3. **Do not merge unrelated pruning.** Accepted ABI29 still contains the stale
   Q_READY branch. Preserve it in both new arms if deriving the arithmetic-only
   experiment from that exact parent, and prove it remains unreachable. The
   separate 3,000-row prune is a different experiment. A test may call the
   unreachable branch unsupported, but should not claim it was removed here.
4. **One source-level difference between arms.** The planned compile-time
   `accumulation_policy.csl` is suitable. The common selector/census scaffold,
   source layout, matrix, input and driver must otherwise match. Compiler
   specialization caused by the policy flag belongs to the measured policy
   implementation; it does not establish a pure arithmetic-instruction effect.
5. **Status needs an explicit successful-call interpretation.** Entry counts
   equal completed Hp/Hq counts only for a successfully joined terminal run.
   Failed or interrupted entries must not be counted as completed science.
   First-Hp selector checks must handle the case in which no Hp occurred.

## Expected outputs and validation independence

No serial CSR recurrence is a faithful golden output for this asynchronous
ordinary policy. A model that copies the new source's policy branch is also
insufficient to detect an incorrect policy mapping. Use independent small
arithmetic/state cases for each region and transition, including cancellation
and signed zero; classify fused/unfused ordinary expressions honestly.

For the actual native solve, keep independent represented-H32/chi32 endpoint
validation and the existing empirical exact-dot gates. First Hp must use its
saved **actual first p**. Last raw Hq must use final `row_input_bits`, bit-bound
to post-P2 terminal q. Neither the earlier water3000 q55/q48 vectors nor their
product results qualify this CHO105 first p. Do not upload an expected p or q.
Intermediate products remain unobserved; authenticated source, the new census
and the final mathematical gates have different evidence roles.

An eight-u32 status export adds two raw reads (initial/final) under the present
capture design: 83 becomes 85 D2H calls, and 65,520 becomes 66,080 raw uint32
words on 35 PEs. Those are prospective interface counts, not observed native
results. The ABI, portable capture contract and numerical auditor all need
matching prospective updates. No existing ABI29 PASS should be relabeled ABI30.
The extra post-run host readback is outside the root-cycle bracket; native
selector/census work and any changed layout remain inside the implementation
being measured.

## Why convergence is a serious risk

The preserved CHO105 numerical readout
`../cho105_review_v1/actual-terminal-v1.json`, SHA-256
`7b5d271d842c131fda288dc451e0abe05f2d259ef64aebe4eea1e1ba874b47db`,
reports 48 updates, 51 H products, 3 checkpoints, 2 restarts and 560 solver
SUMs. Its online residual is `4.861170168624085e-7`, just 2.78% below `5e-7`.
The independently evaluated residual is `4.5748025408444327e-7`; the online
quantity is the relevant observed margin for the controller's stop branch.

Changing Hp rounding can miss the update-48 checkpoint and add work. For an
illustrative case in which the solve needs a full additional 16-update block,
48 to 64 updates requires more than a 25% reduction in average complete-update
cost just to offset the extra updates, ignoring fixed setup and changing
checkpoint costs. An earlier residual-triggered checkpoint could stop sooner;
the 16-update scenario is not a forecast.

Previous water3000 two-H records show 509,463 ordinary and 715,586 compensated
common-root cycles on their frozen q55/q48 inputs, a 28.8% raw-cycle reduction
for that operator experiment. That confirms meaningful compensation cost in a
different setting. It does not establish a CHO105 Hp saving, a first-p quality
result, a complete-solve speedup or a transferable 28.8% improvement. Here,
unchanged scalar work, 560 baseline SUMs, transpose, setup and accurate Hq work
limit the full-solve benefit. Added branches and ordinary-path code can also
consume the 6,096-byte observed CHO105 image headroom.

The right success metric remains accepted cold root cycles, with actual
updates/checkpoints/restarts and endpoint margins reported beside them. The
preserved baseline is 3,708,288 cycles. The plan's 10% follow-up threshold is a
reasonable prioritization criterion, not evidence and not a correctness gate.
Do not infer the SpMV fraction by multiplying the final-Hq bracket by 51.

## Recommendation

Freeze both common-scaffold arms and their auditor before viewing outcomes.
Run only after fresh ELF/input/custody admission. Accept a gain only when every
unchanged numerical gate passes and the complete accepted solve is materially
faster. If costs or convergence erase the gain, preserve the result and stop
this variant rather than changing thresholds or checkpoint frequency.

Even a useful CHO105 improvement would be a small-system engineering result.
It would not settle larger-system feasibility, robustness across frames or
publication novelty.

### Implementation clarification received after review

The implementer has selected a compiler parameter `accumulation_policy=0/1`
propagated through layout, kernel and native module, with all 44 source files
identical between arms. This replaces the plan's illustrative separate policy
source file. It remains a compile-time policy and introduces no runtime upload.
The latch is planned before existing READY consensus; a late invariant error
records failure while draining the existing traffic. These choices address the
dispatch and one-PE early-return concerns above.
