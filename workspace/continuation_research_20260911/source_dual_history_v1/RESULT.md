# Standard auxiliary histories reduce work, but miss the common charge gate

**Disposition: independently verified numerical screen; no quality-matched speedup.** All 20 source-derived auxiliary pairs reached their stopping predicates. None of their checked charge endpoints passed the common online/offline quality gates. The complete dependent sequence is ineligible from step 997 onward.

This is a source-formula FP32 canonical-CSR model, not a reproduction of production LAMMPS's double-precision, half-matrix/MPI arithmetic. No new source trajectory, reference solve, VM, compiler or simulator was used. Candidate charges do not drive the saved MD trajectory.

## What was compared

Both methods used the exact same twenty water3000 R1 H32/Jacobi systems. The new method starts with four zero history slots for each of s/t; it pays its own bootstrap at steps 997–1000 and uses the stock cubic s/quadratic t predictors at every frame. Sequential auxiliary solves retain the source weighted recursive tolerance of 1e-6 and actual maxiter of 400. Every pair pays two initial H products; terminal preconditioning and direction updates remain included.

The source-derived raw q=s-u*t receives a separate two-pass neutral projection and one paid Kahan Hq check. This check does not refine the auxiliaries or change their histories. A failed check remains a failure, even though later diagnostic frames continue from those source-derived histories. Linear-q is the previously qualified charge predictor plus projected correction.

## Audited work and quality

| Window / quantity | Source-derived s/t + one check | Qualified linear-q + correction |
|---|---:|---:|
| Evaluation 1001–1016: total H products |403|745|
| Evaluation: accepted charge endpoints |0/16|16/16|
| Bootstrap 997–1000: total H products |276|203|
| All 20: total H products |679|948|
| All 20: accepted charge endpoints |0/20|20/20|
| Evaluation: logical FP32 scalar reductions |966|7,226|
| Evaluation: true projected charge residual |9.302e-6–1.422e-5|3.232e-7–4.165e-7|
| Evaluation: maximum charge error, e |1.360e-5|4.026e-7|

The common offline limits remain residual 1e-6, maximum charge error 1e-6 e and scaled neutrality 2^-24; online residual 5e-7 is additionally required. All new checked endpoints passed scaled neutrality but failed residual and charge error. Both methods still fail the separately reported old absolute-neutrality criterion of 1e-10 e at every endpoint. These are algebraic criteria, not chemical/force accuracy certificates.

Evaluation source work is 355 Krylov products + 32 initial products + 16 Kahan checks. Bootstrap is 264 + 8 + 4. The source-derived screen also pays 144,000 predictor multiplies and 240,000 predictor add/subtracts during evaluation, 96,000 bytes of persistent auxiliary histories, 1,536,000 history-copy bytes, endpoint copies and the other primitive ledgers in the evidence. Linear-q history capacity is 24,000 bytes. Host model/trace storage is separate from algorithm history storage; neither is a native per-PE footprint.

H calls have different arithmetic costs: the final checks use compensated summation. The work counts above must not be described as device time or a percentage speedup; the endpoint qualities differ.

## What explains the stationarity miss

For r_s=-chi-Hs, r_t=-1-Ht, q_star=s-u*t and actual checked q,

    P(Hq+chi) = P(-r_s+u*r_t) + P H(q-q_star).

The independent audit evaluated this identity using stored vectors and five explicitly counted FP64 diagnostic products per frame. During evaluation, the normalized auxiliary-residual component is 9.310e-6–1.421e-5; the combined reconstruction-rounding/neutral-projection component is 1.627e-7–1.848e-7. Their FP64 identity closure relative to the projected RHS is at most 2.243e-15. The dominant stationarity-residual component is the remaining auxiliary residual, not the final reconstruction/projection term. This is a residual decomposition, not a forward-error bound.

Both auxiliaries meet their **true**, independently recomputed weighted 1e-6 criterion in 17/20 pairs, including 15/16 evaluation pairs. Only s at steps 999, 1000 and 1015 exceeds it. Therefore false recursive convergence alone does not explain all 20 charge failures: the source-derived auxiliary criterion does not enforce the common final-charge criterion. Recursive residual gaps are present and remain relevant for tighter controls. This is an expected distinction between stopping quantities, not a new mathematical discovery or a LAMMPS defect.

## Decision

The current projected method's superiority over standard auxiliary histories has not been established. The next bounded discriminator is a fresh, fully paid auxiliary-seeded projected-correction sequence: generate the same own s/t histories, then let the unchanged qualified projected core correct raw q. Its initial Kahan check replaces this screen's added check. Count every auxiliary and correction operation, with bootstrap reported separately. No hybrid has run yet; see NEXT_EXPERIMENT.md.

A successful result would establish a useful standard-control benefit on this window, not algorithmic novelty. A loss would still leave a reliable pure auxiliary baseline unclosed. Wider workloads, native measurements and a distinct contribution remain necessary before a strong paper claim.

## Execution and reproducibility

- 14 final tiny kernel groups and 9 mocked 2x2 driver groups passed before the actual candidate. Six independent audit groups passed before the actual audit. Earlier synthetic receipts are preserved.
- Candidate ran once, outer PASS/known termination, rc0: 5.5042617 wall / 5.1875 whole-child CPU seconds. No retry or final resource-failure sidecar.
- Independent saved-output audit ran once, outer PASS/known termination, rc0: 4.2489534 wall / 3.953125 CPU seconds. It verified all histories, every saved recurrence/first stop, final checks, input identities and primitive ledgers. Audit correctness PASS is separate from scientific quality FAIL.
- Audit-only H count 859: 659 saved auxiliary products + 20 Kahan replays + 80 saved-reference equation products + 100 endpoint diagnostic products. No factorizations or new solves.
- JSON-only comparison ran once under a 15-second bound; no matrix loads or solves. No process from this unit remains active. Host times above are operational receipts only.

Frozen identities:

| Item | SHA-256 |
|---|---|
| PLAN.md |62aa2872ce0b63bee4a5cefecc3998e21263d77301f5ded4ac96516f866b3d1d|
| kernel.py |43baf050c591daf14b062f3fdb605f833f0c50039decdcfe018ed7ca828e54f8|
| driver.py |4f755bf8a7c950996aad7cf9924b14dd6cdd540d9e5f0de4bc1ea275c5c68fef|
| evidence-v1/result.json |478812f8f9d754c1c3dd65dfcca703d74538d2ea41041f91a32898bbec5d4e49|
| launch-v1/result.json |164ed01ba18ba0fdda2819f8a3e7b6261c251fa2becc0a71429f8b4ed26c1d33|
| review/audit.py |06d0b563392f4f896f3f903dd9eaa65ca26342913e92fddd77243abe0c03f37a|
| review/AUDIT_PLAN.md |e060ff5a5f7a652f2d9bf8b738c4a59023c7c12dcee995ace936888ffc1401fa|
| review/evidence-v1/result.json |c274956f4643a9d16e8ce2da40968539b23c50d43f2bba9ac2eabfda31bed465|
| review/launch-v1/result.json |89ce10df75028dd661c8921a964803016bb78b1e717bdf9fddc4e12419c8e0fe|
| comparison-v1/comparison.json |bf1e111fcedf5fc93e31aa3ef78d4178f7b3484d920fa081c8b24c8946a46abc|

Original reports, presentations, earlier candidates and preserved remote namespaces are unchanged.
