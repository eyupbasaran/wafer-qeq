# Independent association-screen review

The reviewer read the complete original plan, approved execution refinement, model and evaluator. No concrete arithmetic or saved-state-selection blocker was identified in the reviewed implementation. Source execution remains parent-owned.

The model uses canonical FP32 coefficients and all seven recorded postprojection charge states at updates 16, 32, 48, 52, 55, 57 and 58. It performs no charge projection or iterative update. Its complete-row control must reproduce every preserved Hq/gradient/fresh-residual/online-scalar bit. Its second association forms per-row partials for 40 consecutive 75-column blocks, applies each block's own minimal-width FP32 tree, and merges the ordered 40 partials in a 64-leaf tree. Empty blocks contribute positive zero. This is a newly specified deterministic association, not an emulator of native message arrival order.

The producer hashes the existing reference archive for custody but does not extract a reference array or compute a canonical FP64 H product. FP64 casts in its diagnostic inter-association differences do not enter either checkpoint evaluation or decision.

## Independent audit design

The independent implementation derives row/block segments directly from original full-CSR positions. It does not reuse the producer's forty SciPy matrix slices or `RaggedRows` objects. Each source coefficient maps to exactly one segment and canonical position. A separately rounded product and minimal-width tree reconstruct every saved block partial; a separate ordered merge reconstructs Hq and all online FP32 values.

The parent approved the explicit accounting refinement before real evaluation: 14 producer H evaluations, followed by 14 independent audit H-equivalents comprising seven blocked reconstructions and seven canonical H32-as-FP64 residual products. Complete-row audit reuses already authenticated checkpoint bits instead of performing another seven H products. No solve, q update or reference factorization is part of this audit. Canonical true residual vectors are saved as audit evidence for future reuse.

Three tiny synthetic model groups and four saved-array corruption groups passed. They cover empty/nonpower blocks, every partial versus scalar trees, ordered merge, online FP32 arithmetic, altered charge/partial/decision arrays, missing/extra/dtype-corrupt records and count grammar. No actual source inputs were loaded. The two test processes used 0.65625 s CPU and 1.037764 s outer wall in total; the parent was asked to reserve a conservative 2 s against both inclusive 30-second budgets.

The actual auditor checks remaining aggregate budget before and after each state and samples memory. Fixed-q canonical quality is compared against the previously sealed independent quality values; changed online decisions never select another q or trigger a trajectory. A valid rejection of the final saved state is an adverse scientific result, not permission to change the tree or threshold.

## Claim limits

Passing at the saved update-58 charge would establish only arithmetic feasibility at these seven already observed states. A solver whose restart residuals use the blocked association would follow a different trajectory. Its convergence count, accuracy and stopping behavior remain untested. The current native trains, source-tagging protocol and accumulation order have not been changed. Local-tree buffers and final partial arrays are component sizes, not complete native memory or timing evidence.

Reviewed model SHA-256: `6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452`.
Initially reviewed evaluator SHA-256: `7d8a94d4d9877f1369609e988dc9737f16ee64701781d63aca1517d7b6b680c4` (final parent pin must be checked before actual audit).
Execution contract SHA-256: `b8118dbb0031a4e777b5565a55c6320ba522bdf0f85b44588ddd4815e8f9a6cb`.
Independent saved-output auditor SHA-256: `d551d4dd2068994c05a45867e9de04ea46b33c0ca7a2af9df5cbc5ae6c69d5b8`.
