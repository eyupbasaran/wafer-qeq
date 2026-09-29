# Independent saved-state association audit

The single bounded audit passed. It checked all seven saved postprojection states, every 3000-by-40 block partial, every FP32 online field, exact full-row control bits, progressive arithmetic counts, source hashes and final output closure. No solver was run by the audit.

The blocked association leaves all seven online decisions unchanged. At saved update58, full-row online eta is 3.9049257e-7 and blocked eta is 4.5380403e-7; both satisfy the fixed5e-7 trigger. The same saved charge has independently recomputed true eta3.7107879e-7, maximum reference-charge error3.5666572e-7 and scaled neutrality9.5574319e-10. It fails the earlier absolute1e-10 neutrality requirement: its absolute charge sum is1.4007092e-6.

This verifies an alternative association on fixed charges. Its changed replacement residuals can change a subsequent solver trajectory. It does not establish that a blocked-residual solver returns in58 updates, that native SDK reductions use this order, or that the model is a drop-in native implementation.

The experiment used14 production H evaluations and14 independently audited H-equivalents (seven segmented blocked reconstructions and seven canonical H32-as-FP64 products),28 total. Canonical true-residual arrays are preserved separately. Full-row controls were compared with already authenticated saved values, without another full-row multiplication.

Maximum local tree width is64; the largest simultaneously retained local-tree component allocation is12060bytes per model PE. These are array components, not a compiled fit certificate. Sampled audit process RSS peaked at99143680bytes. The completed one-child wrapper charged the inclusive experiment11.7346221 active-wall seconds and11.796875 CPU seconds, including conservative finalization charges, within30seconds. No retry or remote operation occurred.

Evidence: `evidence/result.json`, SHA256 `998adc70627944954fd0ffe5930dfca68d831391df22a1903c57fa4aeb807a9f`. The original unlaunched auditor is preserved; v2 corrected only final-receipt/execution-contract custody and the root-bound budget source before this single actual audit.
