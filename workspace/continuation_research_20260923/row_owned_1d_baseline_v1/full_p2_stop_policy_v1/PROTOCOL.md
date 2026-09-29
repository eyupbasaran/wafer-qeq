# One missing full-row P2 stopping-policy control

Exactly one prospective new case uses naive full-row Hp and Hq, cold q=0,
frame997, the same H32/permutation/chi/B/w and original P2 recurrence. The sole
scientific policy change is `core.ONLINE_TOL = FP32(1e-6)` after checking the
unchanged source's original `FP32(5e-7)`. This changes both recursive checkpoint
triggers and online acceptance. It requires a fresh trajectory; old traces are
never reclassified as this new run.

Period16, cap200, P2 search/residual/initial/checkpoint projections and the
original P1 Hp operator projection remain unchanged. The independently evaluated
true residual and maximum-charge gates remain1e-6; scaled neutrality remains
2^-24. Passing the looser online gate is insufficient without all offline gates.
No threshold or best-iterate selection will be changed after observing outcomes.

The only case ID is `fullrow-P2-naive-all-online1e-6`. One fresh output directory,
one source attempt, a120-second outer watchdog and110-second cooperative guard
are allowed by the prospective plan. A cap is a retained scientific outcome;
transport/timeouts or incomplete traces remain unqualified. Expected later
capture name is `capture-fullrow-P2-naive-all-online1e-6-v1`.

The strict naive-all and naive-Hp/Neumaier-Hq results are reused through their
exact plan, source, vector, output, capture and independent-audit bindings. They
are not rerun. The full-row arithmetic adapter is byte-identical to that pair's
adapter; the plan admits only its naive-all arm.

The saved auditor keeps the original P2 vector/scalar replay and H-call ledger.
It changes the replay module's and copied function scope's online threshold to
1e-6 for both reasons and acceptance; the endpoint auditor remains unchanged.
It checks source/plan/result identities and explicit policy metadata. H products
are not independently recomputed: replay is conditional on saved Hp/Hq. No native
arithmetic, cycle gain, universal compensation necessity or chemistry benefit is
claimed.

Preparation may derive source files and run tiny synthetic tests. **The plan must
not be frozen and the real case must not run until parent review.** There are no
VM, compiler, simulator or network actions in this task. A later positive result
would challenge whether the apparent compensation advantage depends on strict
online stopping; a negative result would apply only to this fixed full-row policy.
