# Two prospective geometric cold host-model screens

Frozen before either outcome. The preserved v1 directory contains unexecuted
drafts only. This additive v2 has two fixed cases, each exactly once with its own
110-second cooperative / 120-second external bound and separate exclusive
capture. Run all-neumaier first, then selective; no automatic batch or retry.

Both frame-997 cases start at q=0, use the represented H32, frozen chi/B/w and
the geometric permutation from the 26 September operator initialization fixture.
All 1000 owners' active CSR coefficients, columns and row pointers are compared
bitwise to that fixture. Neither candidate reads a reference, old trajectory,
old outcome, q55 or q48. The independent saved-output auditor reads the KKT
reference only after the candidate has terminated.

Arithmetic cases:

- all-neumaier: separately rounded Neumaier rows for both Hp and Hq. This is the
  row policy implemented by the current natural-CSL two-H operator; passing a
  host solve still does not qualify the native solver trajectory.
- selective: ordinary forward separately rounded FP32 Hp, Neumaier Hq. This is
  a separate prospective policy. The current two-H Neumaier native qualification
  does not cover its ordinary-Hp mode.

Both reuse the same pinned original P2 recurrence. Every scalar sum first forms
each PE's three-word sum as (a+b)+c, then uses the pinned exact-integer SDK 40x25
ADD model: rightmost own scalar first, other columns increasing; bottom-right
own row first, other rows increasing. Products, inputs and modeled operation
outputs must be normal/zero FP32, with no fallback for unsupported values.
Division and square root remain NumPy FP32 host operations. This is a host
feasibility screen, not native bitwise equivalence, convergence or timing.

Initial/search/residual/checkpoint-charge/checkpoint-gradient projections use
two passes; operator projection uses one. Period 16, maximum 200 updates, online
relative residual 5e-7 and scaled neutrality 2^-24 are unchanged. A cap or
failure is retained; no earlier iterate substitutes for the terminal result.
Host numerical SUM count is 10*K+7*C+4; the strict controller's separate safety
agreements would make 11*K+9*C+5 total SUM calls.

Each saved-output audit checks the complete update/H-call/SUM ledger and the
last returned q in original coordinates. It independently checks the reference
KKT equations and represented-H32/chi32 FP64 projected residual <=1e-6,
maximum absolute charge error <=1e-6, and scaled neutrality <=2^-24. Success
requires the original online candidate and all independent endpoint gates.
The audit does not independently replay every intermediate vector or every H
product. No speed claim, baseline rerun, tuning, or reference-based branch is
allowed. One or both host failures are valid screen outcomes to preserve.
