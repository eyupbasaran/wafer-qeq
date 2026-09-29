# Prelaunch review

This unit evaluates a missing conventional comparator. It does not introduce a
new iterative-refinement method. The chosen policy and common charge acceptance
gate are fixed in PLAN.md before the prescribed twenty-frame run.

## Numerical policy

The root reviewed the complete producer kernel. Both auxiliary systems retain
the source predictor and FP32 Jacobi-PCG primitive association. The source
weighted target is only an inner target. Canonical-row FP32 Kahan products form
fresh auxiliary residuals and the unchanged final charge checkpoint. There is
no projected q correction and no access to reference charges in the producer.

The 400-update limits are cumulative per RHS, with target-before-cap ordering.
Every correction invocation pays an initial H product even from zero. A stopped
RHS can remain frozen while its partner continues. Exact-zero residual skips
are explicit; an underflowed rho with nonzero residual is a breakdown. Every
round pays the joint charge checkpoint before acceptance/cap/stagnation. Only
accepted raw auxiliary endpoints enter private four-slot histories.

## Evidence and operational review

The root read the complete driver and its mock tests. Plan/kernel/driver and
shared source hashes are checked before imports or actual inputs. Inputs are
the closed solver-only bundles from the fixed sequence. Event payloads and
metadata are separately saved and hashed; numerical metadata keeps its type.
Output creation is exclusive. Final resource failure has an invalidating
sidecar even if the earlier result file said complete.

Independent driver review identified a prelaunch error: a returned numerical
breakdown could advertise a complete cost ledger despite unfinished arithmetic.
The driver was corrected before launch to mark and capture this partial
state; ten final mock-test groups passed. Earlier captures remain preserved. A correctly captured
scientific nonacceptance is never an accepted comparator or a cheap win.

The independent auditor replays saved numerical products, every recurrence,
fresh residual, correction commit, charge check, and owned history. It uses
separate arithmetic/references and does not call the producer. The root's tiny
integration test is a separate orchestrator that calls the producer on 3-row
constructed examples and then checks the saved event grammar with that auditor.
Such synthetic runs do not inspect the scientific sequence or set its policy.
Thirteen kernel groups and four root integration groups passed, including a
genuine refinement path on a constructed 3-row scaled matrix. The root read
the final auditor's complete numerical and custody/CLI implementation. A
separate read-only driver/auditor review found no remaining blocking mismatch.

## Interpretation fixed before the result

The headline comparison requires all twenty online and independent offline
checks. Four-frame startup, sixteen-frame evaluation, and the full sequence
remain separate. All attempted ordinary and compensated H products are paid;
logical scalar reductions are not assumed to be packed communication phases.
The root independently recounts normal-path costs from:

- ordinary H = completed updates + non-skipped PCG invocations;
- compensated H = fresh auxiliary residuals + charge checks;
- scalar reductions = 2*(updates + invocations) + fresh auxiliary residuals
  + 3*frames + 9*charge checks.

The last identity applies to the recorded nonzero-source, common-check path.
It is checked against the detailed ledger, not substituted for failure costs.

A reliable auxiliary control that improves on the hybrid weakens the case for
porting the hybrid. A tradeoff is unresolved until accepted-solve native timing.
Neither outcome establishes chemistry accuracy, broad generalization, or a
publishable end-to-end advantage. The fixed window has been inspected before;
it is not a held-out workload. No VM operation is part of this unit.

Final source identities, test receipts and launch disposition will be bound in
a separate exclusive FREEZE.json before actual computation.
