# Blocked FP32 checkpoint: new-session trajectory gate

Prospectively specified on 10 September 2026 after the user's request to continue
experiments. This is a new bounded local CPU operation. The overnight session
is closed; its files, unused budget, controls and deadlines remain unchanged.
This does not start a recurring or unattended 48-hour campaign.

## Scientific question and frozen comparison

Run exactly one new `jacobi_blocked_checkpoint` case from zero on the preserved
water3000 solver-only input. Change only checkpoint Hq association to the
existing 40 contiguous 75-column-block pairwise model. Ordinary SciPy FP32 CSR
Krylov products, NumPy scalar sums, projections, Jacobi preconditioning, period16,
recursive trigger, first-online-return rule and 200-update cap stay unchanged.
Do not rerun either historical CSR or full-row pairwise control.

The old core SHA256 is
`d8b43c4e6d767c1c33ce14914249af48cf211661099a6fc789079da54e0233e3`;
the model SHA256 is
`6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452`.
Copy them byte-for-byte. Limit driver and auditor adaptations to the new paths,
new session time/resource limits and authenticated artifact identities. Review
all differences before actual execution. Do not change numerical algorithms.

The immutable input is
`overnight_research_20260910/resident_fp32_stopping_v1/preparation-v1/solver-only`:
manifest SHA256
`8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3`.
The solver sees only H32, chi32, B32 and w32; no reference or H64 inputs.
Require the preserved independent saved-state block-association audit SHA256
`998adc70627944954fd0ffe5930dfca68d831391df22a1903c57fa4aeb807a9f`.

## Acceptance, accounting and failure

Online stopping remains eta <= 5e-7 and scaled neutrality <= 2^-24. Independently
audit every saved recurrence, all block partials, counters and the first return.
Check the unchanged prefix through update16 before the changed checkpoint Hq
against the old full-row trace. Audit uses the already qualified H32 reference;
no new reference solve. The returned candidate must have true eta <= 1e-6,
max charge error <= 1e-6 e, and scaled neutrality <= 2^-24. Report absolute
neutrality separately, including failure of the older 1e-10 e threshold.
These are numerical gates, not established force or trajectory tolerances.

An online false acceptance, cap or breakdown ends this fixed-policy branch.
No tuning, second source case, retry or continuation from a saved endpoint in
this operation. Infrastructure failure is reported separately and preserved.
One successful case permits a subsequent prospectively defined gate; it does
not itself authorize multiple data cases or establish broad reliability.

## New operation limits

- New aggregate allowance: 180 seconds each of computational active-wall and
  complete process CPU for synthetic tests, the source trajectory and its audit.
  This is a new session allocation, not reuse or reset of the old ledger.
- Reserve a conservative 20 seconds each for derivative preparation/final
  evidence work; charge measured synthetic work separately. Source child at
  most30 seconds, independent actual audit child at most60 seconds.
- No actual source or actual audit starts at/after 12:00 UTC on 10 September.
  Each launcher clips allowance to this cutoff and aggregate remaining budget,
  reserving10 seconds for bounded termination and1 second for final recording.
- Single-thread numerical environment; sampled2GiB RSS and output limits;
  at most one child per launcher and no automatic retry. Preserve partial output.
- All real source/audit invocations are root-owned and require reviewed sources,
  passing synthetic gates and pinned hashes. Subagents may prepare/review/test
  only within separately assigned files and measured allocations.
- No SSH, VM, compiler, simulator, physical hardware, purchases, cleanup,
  report/presentation changes or external communication in this gate.

## Interpretation

This CPU model is not the native SDK accumulation order or SDK global reduction.
Success is a development-case feasibility result, not a speedup. Failure is
evidence against this exact policy, not all FP32 QEq or all residual replacement.
Do not divide an unsuccessful control's iteration cap by a successful count.
