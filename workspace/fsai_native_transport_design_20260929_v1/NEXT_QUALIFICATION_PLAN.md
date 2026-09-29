# E3b proposal: one implementation and compile gate, not a full solve

Status: **proposal only**. E3a closes the local schedule/model work. The former
VM research window ended on 29 September at 14:00 UTC; neither this document nor
the latest local continuation silently reopens it. No remote launch command is
provided here. Root owns any future remote action; a new explicit window and
VM keep-running/shutdown policy must exist before remote qualification.

## The single next question

Can the preserved ABI30 selective-accumulation image accommodate the 21-phase
G/GT engine, its required witnesses and an unambiguous completion dispatch,
without changing H, numerical acceptance, or the timing boundary?

Answer this before spending a simulator run on arithmetic or QEq. Do not use
two-H extrapolation to promise a completion time. Do not start another long
water3000 solve. A compile success is not a transport or numerical pass.

## Local implementation order

1. Freeze a fresh source namespace based on the parent SHAs in
   `SOURCE_BINDINGS.json`. Reserve a new ABI after checking the registry; never
   edit ABI30 evidence or silently reuse its identity for a changed image.
2. Generate a **layout-only** schedule module from the frozen endpoint tables.
   Return one owner row plus common census, G/GT masks and owner coordinates;
   pass that small struct to each PE. Separate host-side decoding verifies all
   35 rows against the original topology. Do not import the 35-row selector as
   runtime PE code. Keep GT as role reversal rather than a second table.
3. Add private buffers from MEMORY_LEDGER_V2, explicit state/epoch caps, a
   two-action witness layout and a factor dispatcher. Implement packet-only
   entry points first. Preserve the old H/controller/transpose entry points.
4. Integrate task22 ownership and all-reduce join states with explicit enum
   discrimination. Trace every issue -> callback -> join -> continuation path;
   verify that old prepare, BOOT and root-broadcast hooks cannot steal a factor
   completion or overwrite timing. No new local task/color allocation is assumed.
5. Add G and GT CSR row evaluation only after gather coverage, with the E2
   frozen coefficient/column/row order and explicit f32 operations. The setup
   action computes `middle=G*1`, `w=GT*middle`; apply computes `middle=G*r`,
   `y=GT*middle`. No factor builder executes on the device or inside this gate.
   Require finite intermediates and the preserved projected-PCG setup rules.
6. Keep the full parent solver reachable in the qualification image. A tiny
   packet-only image that lets the linker discard the real solver cannot
   establish integrated fit. Identify retained symbols/reachability in the
   linked-image audit. If this is not provable, label fit unresolved and stop.

This stage is implementation work, not a license to relax a failing host or
numerical gate. If source review reveals an unavoidable unsafe receive-length
contract, callback ambiguity, or new routing requirement, stop and redesign
explicitly rather than adding retries or silently switching to a weaker control.

## Proposed compile-only envelope (requires fresh admission)

Allocate one **120-minute** phase; these are proposed enforced caps, not observed
completion estimates. If setup consumes its cap, do not borrow from retrieval.

| Segment | Maximum allocation |
|---|---:|
| Local implementation/review and source freeze | 45 min |
| Pinned-VM identity/SDK/process/guard preflight | 10 min |
| One compiler process | 20 min |
| Owned termination/reconciliation | 2 min |
| Packaging, retrieval and hash verification | 10 min |
| Local all-35-image resource audit | 15 min |
| Evidence publication | 8 min |
| Unallocated safety reserve | 10 min |

Admission must first validate the supervisor's process-group ownership and
bounded termination/evidence collection. Root verifies boot ID, exact SDK
build, no other science processes, guard identity and shutdown policy. Reject
if any complete hard bounds plus evidence reserve exceed the new deadline.
After an uncertain launch, observe and reconcile that launch; never blindly
retry. At most one frozen compiler invocation is admitted in this phase.

Compile gate PASS requires: compiler exit0; all 35 PE images and symbol/map
evidence retrieved; exact source/compiler identities; reachable original H and
solver path; finite complete code+data+stack/SDK resource accounting for every
image; explicit task/queue/color ownership with no collision; all allocated
witness/CSR/cache arrays present as intended. Unknown stack or SDK obligations
are unresolved, not zero. Preserve failure/partial evidence on timeout. No
simulator run follows automatically, even if compilation passes.

## The later simulator qualification, only after compile PASS

Its runtime and evidence bounds must be set in a separate admitted window.
The 42-phase schedule does not supply those bounds. Before launch announce
the exact action, namespace, caps and uncertainty to the user.

### Q1: closed fixed-length packet qualification

Run the real 5x7 integrated image's **packet-only** entry point for four
products: setup G/GT, then one apply G/GT, epochs1..4. Use distinct deterministic
finite-f32 bit patterns for each owner/product (not arbitrary NaN-producing
u32 values). The two GT gathers use distinct prescribed operands here; this
test validates transport and reset, not factor composition.

Read back all 35 caches/demand masks, terminal states, all phase censuses and
tag-error fields. Q1 PASS requires exact expected bits at every demanded index,
no unintended reads/writes, send/receive counts matching every scheduled batch,
zero errors, monotonic epochs, exact four-product completion and cleared arms.
Use four product-specific host launches within one simulator session, preserving
epoch state between them. After each product completes its common join, return
to the host and read every PE's full cache before authorizing the next product.
That is 14,700 bytes/product and 58,800 bytes total cache readback; no simulator
rerun is needed. These readback barriers are **qualification-only**, do not prove
uninterrupted product handoff, and cannot be part of a timing claim. Q2 then
checks the actual composed handoff without intervening host readback. The current
1,914 B ledger does not include four full cache snapshots; it covers one live
cache plus the two-action numerical witnesses and phase censuses. Export and
audit the cache symbol before compilation. Entries in nonlocal owner blocks
that were not received must retain the declared poison. Received blocks contain
all three words, including any columns not needed by this PE's CSR rows; those
are intentional writes, not an error. Do not read unpopulated arithmetic operands.

SDK-header corruption and arbitrary spurious task activation are not covered
by Q1's closed-sender contract. A stalled or missing callback is a failed or
inconclusive bounded qualification, not permission to weaken correctness.

### Q2: one setup and one factor application

Only after accepted Q1, run the composed frozen factor actions on the exact
approved test vectors. Retain both input/middle/output triples and all per-phase
censuses. An auditor outside the device arithmetic path compares G*input and
GT*middle separately against the frozen host reference, including all owners,
then verifies w/y projection requirements. Establish an explicit bitwise/tolerance
contract before launch based on compiler FP behavior; do not select a tolerance
after seeing device results. No solver acceptance can be inferred from Q2.

Q1 and Q2 could share a single frozen source/image but are separately admitted
actions. No runtime, cycle advantage or total completion time is promised.

## Only then: a genuinely matched native comparison proposal

Use a fresh, cold, already-exposed CHO frame (E2's predeclared frame7 is a
candidate), fixed initialization, exact matrix/order and identical acceptance
and true-residual check policy. Strong control is the preserved accurate
**ABI30 policy1: ordinary Hp plus parallel-Neumaier Hq**, with its Jacobi path.
Candidate differs only in the preconditioner and unavoidable counted work.
Both images must have matched diagnostics and timer contracts and independently
accepted final results. A cubic/warm predictor comparison is a different
experiment; do not fold E2's warm-sequence H reduction into a cold speedup claim.

Count cold setup (including G*1/GT and projected setup), preconditioner products,
all H work and all joins inside the same declared common-root bracket. Continue
to disclose excluded initial BOOT and final broadcast tail; record host wall
time separately. Host factor construction/upload and reuse amortization must
also be reported separately, never hidden by calling a frozen factor free.
One pair of accepted solves establishes only a case-specific comparison; repeat,
coverage/ordering generalization and failure behavior would remain publication
gaps. No new comparison is approved or launched by this proposal.

## Stop conditions and decision record

- Compile cannot retain both paths or fit all images: STOP, preserve evidence.
- Resource/callback/header invariant unresolved: STOP before simulator.
- Q1 incomplete/wrong/stalled: STOP before arithmetic; no weaker serial fallback
  or automatic resubmission in the same frozen experiment.
- Q2 wrong: STOP before solver; preserve the exact failing intermediate.
- All qualification gates pass but no matched runtime bound fits: STOP after
  qualification, not an extrapolated success declaration.
- A matched run is slower: report the negative result with its decomposition;
  do not retune gates or substitute a weaker baseline.

The credible research direction is **accurate fixed-factor preconditioning with
auditable sparse communication**, conditional on these gates. E3a alone is an
engineering feasibility result, not a publication-ready contribution.
