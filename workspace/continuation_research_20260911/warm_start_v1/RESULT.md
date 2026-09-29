# Previous-charge control: twenty independently checked solves

11 September 2026. Completed local FP32 experiment on the qualified water3000 R1 sequence, MD steps 997–1016.

All twenty returned charges passed the independent represented-system accuracy gates. The sixteen evaluation steps required 44–46 corrections each. This establishes a usable standard baseline; it does not establish a new optimization or a Cerebras speedup.

## What ran

The projected solver started step 997 from zero and each following step from its own preceding returned FP32 charge. Source charges, source histories and reference solutions were excluded from its input bundles. Every frame paid an initial charge projection and compensated Kahan residual check. The denominator, online thresholds, period-16/check-on-candidate schedule, restart rules and 200-update cap were unchanged.

Steps 997–1000 are paid bootstrap. Steps 1001–1016 are the evaluation window. These are adjacent samples from one development trajectory, not sixteen independent workloads.

## Accepted-solve work

| Scope | Frames | Krylov updates / H products | Checkpoint H products | Total H products | Logical FP32 scalar reductions | Restarts |
|---|---:|---:|---:|---:|---:|---:|
| Bootstrap, 997–1000 | 4 | 184 | 24 | 208 | 2,024 | 16 |
| Evaluation, 1001–1016 | 16 | 706 | 97 | 803 | 7,803 | 65 |
| Complete sequence | 20 | 890 | 121 | 1,011 | 9,827 | 81 |

Bootstrap update counts were 53, 44, 43 and 44. Evaluation step 1001 required 46 updates and seven checks; each of steps 1002–1016 required 44 updates and six checks. The median evaluation count was 44 updates; no frame passed its initial checkpoint without corrections. Every checkpoint count includes the initial check; the one-per-frame initialization marker is not an additional H product.

Checkpoint and Krylov products have different arithmetic costs. Across evaluation, Krylov products performed 889,405,352 coefficient multiplications. Checkpoints performed another 122,198,644 coefficient multiplications and 488,794,576 Kahan add/subtract operations. Counts of H products or logical reductions alone are not timing models or native collective-call counts.

The full primitive ledger, including preconditioner applications, projections and vector operations, is retained in `review/evidence-v1/result.json`. One FP32 previous-charge vector uses 12,000 bytes of interframe history. This is not the full solver footprint or a per-PE SRAM estimate.

Input preparation also constructs B = FP32(1 / FP64(diag(H32))) and w = B for every frame. Across twenty 3,000-row frames, the source expression entails 60,000 FP64 reciprocals, 60,000 FP32 B casts and 60,000 w element copies, separately from coefficient/chi casts. This is a source-derived logical setup ledger, not measured machine instructions. Reference factorizations and audit recomputation are reported separately below.

## Independent quality

| Endpoint measure | Fixed gate | Worst over all 20 frames |
|---|---:|---:|
| True projected relative residual of represented H32 | 1e-6 | 4.503575e-7 |
| Maximum charge error against cross-checked reference | 1e-6 e | 3.590275e-7 e |
| Scaled neutrality | 2^-24, approximately 5.960464e-8 | 1.743444e-8 |

All twenty complete traces, first-return decisions, initial checkpoints, history handoffs and arithmetic ledgers passed. No false acceptance or invalid dependent continuation occurred. The independent auditor checked all source-to-FP32 input conversions and the saved auxiliary/KKT reference equations without rerunning a reference solve or the candidate.

The old absolute-neutrality criterion, 1e-10 e, passed at none of the twenty endpoints. The maximum absolute charge sum was 2.557039e-5 e. The present PASS refers to the explicitly frozen scaled-neutrality criterion; it must not be reported as satisfying the old absolute criterion.

These checks establish algebraic accuracy for the represented H32/chi32 systems. They do not certify physical force accuracy, the H64-to-H32 charge perturbation, global positive definiteness, or a rigorous reference forward-error bound.

## Interpretation and next decision

The evaluation initial true residuals lie between 0.016074 and 0.017225. Reusing the previous charge therefore leaves meaningful correction work in this implementation. A matched zero-start sequence has not run, so no warm-start speedup ratio is available. The earlier single-frame result is not a valid sequence-wide denominator.

The saved traces also show a late stopping tail: a typical evaluation frame first triggers a recursive candidate near update 40 and returns at update 44, after additional fresh checks. That visible tail is about four updates; it does not explain all 44 updates. The stricter online threshold (5e-7 versus the 1e-6 offline residual gate) also matters. These observations do not prove that rounding or restarts caused the total iteration count.

The next small controlled test is a candidate-owned linear charge predictor, with separately rounded FP32 multiply and subtract: q_initial = FP32(FP32(2 * q_previous) - q_previous_previous). Its main purpose is to determine how much work ordinary extrapolation already removes. Record the initial residual, first recursive-candidate step, subsequent rejection tail and total accepted-solve cost. Keep thresholds and restart rules fixed. See `NEXT_EXPERIMENT.md`.

This prioritization inserts a small one-mechanism test before the stronger dual s/t-history baseline anticipated in the original plan. Linear charge prediction is a standard control and is distinct from extrapolating the two auxiliary solutions. A matched cold sequence, competent candidate-owned dual-history control, broader workloads and native accepted-solve measurements remain necessary for stronger claims. No publishable novelty has been established by this experiment alone.

## Execution and evidence

Each actual stage ran once locally and terminated normally within its outer bound. No VM connection, Cerebras compiler/simulator run, physical execution, cleanup or shutdown occurred in this continuation. Prior reports and presentation versions were untouched. No process from these three stages remains active.

| Stage | Outer wall seconds | Outer CPU seconds | Extra work outside candidate ledger |
|---|---:|---:|---|
| Input/reference preparation | 116.500603 | 111.421875 | 40 LU factorizations, 40 solve calls / 60 scalar RHS solutions, 80 validation H products |
| Candidate sequence | 19.730767 | 18.687500 | Host execution, tracing and serialization; not device timing |
| Independent saved-data audit | 13.556661 | 13.031250 | 1,212 audit-only H products; zero factorizations, solves or candidate invocations |

The audit-only H total is 80 reference-equation checks + 890 Krylov trace products + 121 independent Kahan checkpoint products + 121 FP64 checkpoint-quality products. Root verified the successful outer receipt, all six frozen audit source identities, final scientific gate and absence of a final resource-failure record.

SHA-256 evidence identities:

- Qualified temporal source: `ba2530d8436dcaa8667af3264bca8ec47c49b00c3f10a17dd311c84a9a24fc32`.
- `inputs/evidence-v1/result.json`: `2d4bb46381517a74dc7d1187e910792a5b29084532615feedbebffabc90584cb`.
- `inputs/launch-v1/result.json`: `dc6cf0e3c7210dfe30d8baa8c43436e591c00af50df4fe5b0c0e33979b3bd6fe`.
- `candidate/evidence-v1/result.json`: `321d96228316b2457ef3c05fb8c6e26bf0f907da25dd9d4ee0e5735d41f15477`.
- `candidate/launch-v1/result.json`: `b3506a82849a1985300896eaa387b9e9296b6acced8aaa1ff7c704d21487e92e`.
- `review/evidence-v1/result.json`: `f1a60797f3442f1e8f49fa111c3579f420f5fab16abfb9aa8b8dc4a579cce0ee`.
- `review/launch-v1/result.json`: `91ad2b729bb000fa7663109dcf1de0c18c4bd9285071afbaae7225bab5ef3f8c`.

The launch receipts record exact source/plan pins, arguments and process bounds. Per-frame audit JSON retains endpoint values and every checkpoint quality result. The source-qualified window and all earlier failures remain preserved.
