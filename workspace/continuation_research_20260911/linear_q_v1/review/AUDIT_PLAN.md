# Independent saved linear-q sequence audit

11 September 2026. Prospective audit-only adapter for `../PLAN.md` (`493f89e1fcb37140671bfc6dc5e16e91b6189af44b7b847bfbb7aada0e372412`). Root alone authorizes one actual saved-output audit after candidate termination. No source generation, reference factorization, candidate solve, VM or network operation is performed here.

## Unchanged proof and inputs

The five numerical/source helpers are byte-exact copies of the qualified previous-charge audit: `audit_common.py`, `audit_trace.py`, `trace_contract.py`, `independent_association.py`, and `check_equations.py`. The complete source-prescribed systems, represented H32/chi32/B32/w32 bits, closed reference-free solver bundles, auxiliary/KKT saved equations, every complete FP32 recurrence/checkpoint, first-return decisions, and the entire core cost grammar retain the same checks and tolerances. Twenty existing references are checked using 80 separately counted audit-only H products and zero factorizations/solves. Candidate trace auditing adds one independent product per saved Krylov update, one Kahan H-equivalent per checkpoint, and one canonical represented-system true-quality product per checkpoint.

Input/reference preparation is fixed to `warm_start_v1/inputs/evidence-v1/result.json`, SHA `2d4bb46381517a74dc7d1187e910792a5b29084532615feedbebffabc90584cb`; outer `dc6cf0e3c7210dfe30d8baa8c43436e591c00af50df4fe5b0c0e33979b3bd6fe`; isolated sequence `98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b`. Authoritative source window and every per-frame source output retain the old fixed identities. Nothing is regenerated or sourced from a prior candidate's charge arrays.

The fixed previous-charge comparison is authenticated by audit SHA `f1a60797f3442f1e8f49fa111c3579f420f5fab16abfb9aa8b8dc4a579cce0ee` and outer SHA `91ad2b729bb000fa7663109dcf1de0c18c4bd9285071afbaae7225bab5ef3f8c`. This adapter binds their metadata only; root may compare separately authenticated JSON counts after both sequences are qualified.

## Narrow new checks

`predictor_contract.py` imports no candidate module. It reconstructs incoming FP32 bits from this audit's own preceding saved endpoints: zero at 997; an exact copied previous return at 998; then a separately rounded FP32 multiply by two followed by FP32 subtraction of the older return. Intermediate overflow is rejected, not hidden by widened/fused evaluation. Predecessor order, raw charge identities, incoming hash, trace initial-charge bits, all predictor metadata and every history commit are checked independently.

The external seven-key predictor ledger counts element multiplies/subtracts, input copies/bytes, zero initialization, and committed history copies/bytes separately from unchanged core counters. At most two *algorithm history data* vectors are retained: 24,000 bytes for N=3,000, plus a named 12,000-byte incoming buffer. This is not total process, core, transient-validation or per-PE memory. Reference shifts are not charged as vector copies; every accepted return, including the final return, pays one history copy. No commit/copy follows a cap or numerical breakdown.

Strict metadata comparison rejects unknown keys and bool-as-integer counters. A false online acceptance invalidates that frame and every dependent continuation; all attempted work remains reported. A numerical-breakdown capture is preserved but cannot receive a complete arithmetic proof from this checker. There is no substitution of a later/better endpoint.

Verified per-frame diagnostics include initial online/true eta, first recursive-candidate update and updates after that first candidate. These are descriptive; they do not by themselves establish a cause of convergence or restarting cost.

## Accuracy and interpretation

Unchanged offline joint gate: represented-system true projected eta <= 1e-6, maximum charge error against independently equation-checked represented-H32 reference <= 1e-6 e, and scaled neutrality <= 2^-24. The stricter online eta threshold is FP32(5e-7). Old absolute neutrality <= 1e-10 e remains a separate diagnostic, not silently treated as matched. Residual and reference checks are numerical validation, not a spectral/positive-definiteness or rigorous forward-error certificate.

The matrices are prescribed by saved source MD. These candidate charges never drive the source trajectory: no coupled-MD stability, force accuracy, broader-workload generality, novelty, native speedup or hardware-performance claim follows. Bootstrap 997–1000 is paid; all evaluation frames 1001–1016 are retained.

## Bounds and tests

Use the existing pinned single-child single-thread watchdog `temporal_source_v1/validation/local_once.py` SHA `40fd6d482ac01936de57767dfebec28a4c12078a0e6fa89c554e96da19e8d5e0`, outer 180 seconds and inner 170 seconds. Inner sampling retains the qualified 2 GiB RSS / 64 MiB new audit-output bounds. Source/candidate/reference identities are rehashed after use. Root binds all seven audit source hashes before launching and compares the returned source inventory afterward. A stalled library/file call is bounded by the outer process guard, not merely the inner sampler. No retry.

One synthetic test process ran once: 10 groups PASS, complete child CPU 0.375 seconds, outer active wall 0.44920689999707974 seconds. It read no actual source arrays and invoked no candidate/reference. Receipt `tests-v1/result.json` SHA `5e90a42bb58d282251093fdd08dc2edac816f9b1bd1a1b29df2118ec123eaea3`; test source `test_predictor.py` SHA `5e06ebf36e552926a58f3888ddbd74805ba3c5d7e9e21733bae605b32e1f0864`. Coverage: zero/previous/linear startup, independent scalar rounding, subnormal and signed-zero bits, separate intermediate overflow, bad order/shape/dtype/nonfinite history, all metadata lanes, commit/failure retention, external totals, dependent false acceptance, diagnostic extraction and import/syntax scope. The unchanged numerical helpers retain their earlier qualification rather than rerunning actual trajectories.

## Root launch interface

After actual candidate completion, root supplies authenticated candidate result and outer hashes (the only unknown capture identities). Use the following option set with all paths absolute:

```text
python -B temporal_source_v1/validation/local_once.py
  --output linear_q_v1/review/launch-v1 --limit 180
  linear_q_v1/review/audit_saved.py
  --preparation warm_start_v1/inputs/evidence-v1/result.json
  --preparation-sha256 2d4bb46381517a74dc7d1187e910792a5b29084532615feedbebffabc90584cb
  --preparation-outer warm_start_v1/inputs/launch-v1/result.json
  --preparation-outer-sha256 dc6cf0e3c7210dfe30d8baa8c43436e591c00af50df4fe5b0c0e33979b3bd6fe
  --candidate linear_q_v1/candidate/evidence-v1/result.json
  --candidate-sha256 ROOT_PINNED_CANDIDATE_RESULT_SHA256
  --candidate-outer linear_q_v1/candidate/launch-v1/result.json
  --candidate-outer-sha256 ROOT_PINNED_CANDIDATE_OUTER_SHA256
  --plan linear_q_v1/review/AUDIT_PLAN.md --plan-sha256 ROOT_PINNED_THIS_PLAN_SHA256
  --input-plan warm_start_v1/inputs/PLAN.md
  --input-plan-sha256 83c8b26a7c98e441a0702f49bf8b99bd52ed5e65fa6d705e2ee8f69c0a791912
  --candidate-plan linear_q_v1/candidate/PLAN.md
  --candidate-plan-sha256 ad682f222011e36d94582a79119c143433d50d198e86ebba032e098ea138e31b
  --generate-window-sha256 ebe10ec3540f896e5ad9e70ab3d14fc034d29ce3f6ad8b6e5004266d8712fe20
  --reference-math-sha256 cac960f74267af6a81978f2af3b9f12a2ca9fe16ffe4593236e2eecb80a131a9
  --driver-sha256 764aceb0b86b838734bbf8128999ef8398da57e8e7d94f451a7eeea427d31a22
  --predictor-sha256 aca7d1f7e8e35a961eca4c6987511f4d6fd09f489adc4a75662c77b533d3e199
  --core-sha256 0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a
  --kahan-sha256 79948993a76e8e28dedec9abe7a91325c0e3e4fcdef8ef2f0b06527b70fa4958
  --blocked-sha256 6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452
  --output linear_q_v1/review/evidence-v1 --allowance 170
```

Paths above share absolute root `C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/`; expand before invocation. No launch was performed by the auditor author.

Root pre-audit clarification: the completed candidate invocation bound its implementation contract `candidate/PLAN.md`, which implements the unchanged root experiment plan. The two candidate-plan CLI entries above were aligned to that observed invocation before the audit's first launch. No numerical code, threshold or evidence was changed.
