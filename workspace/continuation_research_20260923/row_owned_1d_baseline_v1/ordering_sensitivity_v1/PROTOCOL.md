# Coordinate-order sensitivity of the same QEq problem

Six prospective cases use the same represented frame998 H32, chi, B and w.
The fixed order is identity, then NumPy Generator(PCG64(seed1)) new-to-old
permutation; each ordering runs ordinary, pairwise and Neumaier Hq in that order.
Hp remains naive. The prior seed0 frame998 outcomes are retained without rerun.

Both full permutation archives and inverse mappings are frozen before any solve,
followed by the six-case plan. A row/column transform H[p,:][:,p] and vector
transform chi/B/w[p] describe the same problem. CSR columns are sorted after
permutation. Thus arithmetic ordering changes in dot products, H products and
projections; this is not an isolated Hq perturbation and is not new chemistry.

Each case is an independent zero start. Original cold P2, period16, cap200,
online1e-6, offline residual/charge1e-6 and neutrality2^-24 remain unchanged.
Authenticated core, models and adapters are reused. Each case has one120-second
outer watchdog with110-second cooperative checks; the fixed batch is at most720
seconds with no retry. Failed/capped cases remain in the six-case denominator.

Known-answer/reference files and the old seed0 comparison are confined to the
separate audit-inputs.json. The scientific runner reads only its frozen H32,
chi/B/w and permutation files. The saved auditor maps q back with old_to_new and
uses the original-coordinate represented H32 and independently qualified reference.
No result is selected by best iteration. CPU work counts are not native timing.

Source preparation and tiny tests create no plan or scientific result. Root review
precedes prepare.py. Then run_batch.py --plan-sha256 <exact SHA> runs the one frozen
six-case batch; individual cases retain the same explicit case-id interface.
