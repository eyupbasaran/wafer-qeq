# Method-owned warm-start falsifier

Two prospective host cases use complete CHO105 frame 1 in original atom order. Residual-update constrained CG starts from its own accepted frame-0 charge. Reliable two-auxiliary PCG starts from its own accepted frame-0 s and t. No state crosses methods; no reference charge enters a solver. Previous states are reused directly without extrapolation.

The target matrix, arithmetic, 7×5/L3 SUM association, online tolerance 5e-7, offline residual and charge tolerances 1e-6, neutrality 2^-24, and period 16 remain unchanged. Projected CG pays a step-0 charge projection, accurate Hq and fresh residual check. Nonzero auxiliary guesses take the existing paid initial Hx branch; only exactly positive-zero correction guesses retain H(0) elision. All initialization products count. Bounds remain 200 projected updates or 400 updates per auxiliary RHS and eight refinement rounds.

Preparation freezes both case IDs, target inputs, owned prior-state bytes, source identities and a separate audit-only reference contract before either solve. Each case has one 120-second outer/110-second cooperative bound, no retry. Cold frame-1 outcomes remain unchanged. This is development-trajectory sensitivity, not held-out chemistry or native performance.

The saved auditor rechecks owned-history custody and existing references without factorization. Projected replay covers checkpoint arithmetic, the complete operation ledger and first paid Hq; later products/recurrence remain conditional. Auxiliary replay covers every saved H product, event and cost ledger. Both require unchanged independent endpoint gates; failures and caps remain in the denominator.

After parent review, prepare.py freezes the plan. Run each `run_case.py --plan-sha256 SHA --case-id CASE` under local_once.py --limit 120. Audit with `audit_saved.py --plan-sha256 SHA --audit-inputs-sha256 SHA --output audit-result-v1.json`. Preparation requires source-tests-v2 and audit-tests-v2 passed captures. The original failed test captures remain unchanged. No source edits after handoff; no real trajectories in toy tests.
