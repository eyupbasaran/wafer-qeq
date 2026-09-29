# Genuine consecutive QEq source window

11 September 2026. All 20 consecutive source frames passed full sparse qualification with the reviewed storage-equivalence correction. The source operation, independent history audit and final local qualification terminated normally. The original failed qualification remains preserved.

## Completed source work

The pinned LAMMPS water3000 R1 lineage ran continuously from step 0 through 1016 in a matched stock/exporter pair. The output-only exporter retained complete matrices and actual four-slot auxiliary histories at all 20 steps 997–1016. It did not insert a new fix at 997 or restart from a dump. Both source runs and the fresh exporter build terminated normally.

The retained stock/exporter state dumps are byte-identical. An independent saved-data audit checked 21 observed states, 12 thermodynamic observations, all 20 histories and all 19 adjacent history links. All 120,000 reconstructed predictor values matched bit-for-bit. The preserved earlier step-0 and step-1000 observations also matched. These checks cover retained observations; they do not prove equality of every unobserved internal state.

The exact capture contains 79 files / 1,170,082,096 bytes. Its inventory SHA-256 is `c6bf45b4b48dae199c0ddad095783ec5d4e93c6714b695e4c0a9a3fc21edec13`. The lineage audit result SHA-256 is `184f8a666d007bbc02ea347c4b419a6e0369fb7362462a0fe1fc028f4334f736`.

## Preserved validation failure and diagnosis

The original full sparse qualification passed frames 997 and 998, then stopped at 999 after 15 total validator H applications. Only the exact post-zero-elimination CSR pattern gate failed at 999. All 628,294 raw interaction pairs matched in identity and count; displacement, coefficient, source residual and charge checks passed under the original tolerances.

A separate read-only local diagnostic isolated atom pair 770–2046 at distance 9.9993297288449 angstrom. Its exported coefficient is 1.1664405510134007e-14; the independent calculation produces exact zero. Both are within the existing 2e-12 absolute coefficient tolerance. Zero elimination therefore removes two symmetric stored entries in only one representation. This explains the exact-pattern failure. Near-cutoff polynomial cancellation/rounding is consistent with the evidence; the diagnostic does not identify a unique compiler or arithmetic cause.

The v1 failure remains in `validation/evidence-v1`, with normal known termination recorded in `validation/launch-v1/result.json`. The diagnostic remains in `pattern_diagnostic_v1/evidence-v1/result.json`; it performed no H applications or solves. The implemented correction permits only support differences completely explained by matched raw zero/nonzero coefficients within the unchanged tolerance. It keeps raw-interaction completeness mandatory and leaves every source coefficient intact. Twelve author synthetic/source tests and five independent root test groups passed before the corrected actual qualification.

## Complete-window result

Revision2 independently reconstructed and checked every raw interaction at every frame 997–1016. All 20 frame verdicts passed. It rechecked full source and saved-output inventories, code, plan and lineage identities. The parent process reported exit 0, known termination and compliance with its unchanged 600-second CPU/wall bound; no final resource-failure file exists.

- Source CSR nonzero count ranges from 1,259,588 to 1,259,928 per frame.
- Maximum absolute source/reconstructed coefficient difference: 2.43094e-14, below the unchanged 2e-12 limit.
- Largest freshly recomputed source weighted residual: 9.95179e-7 for s and 9.90855e-7 for t, below the fixed 1.05e-6 source-validation limit.
- Maximum absolute total charge: 3.81029e-13 e, below the source 1e-10 e limit.
- Five frames had one matched raw zero/nonzero coefficient difference each: 999, 1005, 1009, 1011 and 1012. All five support differences were fully explained under the reviewed rule. The largest involved coefficient was 2.06119e-14. Every other frame had identical stored support.

The corrected qualification used 100 validator H applications, 237.890625 whole-child CPU seconds and 249.4674723 wall seconds. Peak sampled RSS was 254,046,208 bytes; peak sampled output was 221,360,845 bytes. These are qualification resources, not solver or device performance. Including the preserved v1 operation, the two real-window qualification operations used 115 validator H applications in total; the intervening isolation diagnostic used none.

Exact source FP64 CSR matrices and atom/source/history arrays are saved for all 20 frames under `validation_v2/evidence-v1/frame-STEP/`. The successful result is `validation_v2/evidence-v1/result.json`, SHA-256 `ba2530d8436dcaa8667af3264bca8ec47c49b00c3f10a17dd311c84a9a24fc32`. Its whole-child receipt is `validation_v2/launch-v1/result.json`, SHA-256 `302b6124090ef9b5d8b829932bf24781a7a452a29d8084d182b2b9250e8c90f5`.

Source residual norms differ from the common projected-charge gates used for our FP32 candidates. Passing these source checks is not a high-accuracy reference-charge qualification or global positive-definiteness proof.

## Meaning and limitations

This work creates a genuine temporal test input. It establishes no warm-start benefit, accelerator speedup or publishable optimization. The source s/t work counts are 15–16 / 7–10 H applications per frame, including initial residual products; these are source FP64 counts under its own stopping rule, not a quality-matched FP32 comparison. No represented-H32 references or candidate sequence have been run on this window.

The next decision experiment is described in [NEXT_EXPERIMENT.md](NEXT_EXPERIMENT.md): measure ordinary candidate-owned previous-charge warm starts at common accepted-charge quality before developing anchors or correction methods. This is one short water trajectory, not an independent chemistry test set or evidence of equilibrium/force accuracy.

## Operations and preservation

There were three SSH connections: one read-only preflight, one source execution/transfer, and one separate read-only status diagnostic while transfer was pending. The execution connection completed with exit 0 and verified retrieval in 665.906 seconds. The source pair was not retried. No further VM connection was used for local source qualification.

The fresh remote namespace is `/home/ubuntu/qeq-temporal-source-20260911-v1`. Previous source trees, results, report and presentation versions were preserved. No cleanup, VM shutdown or physical Cerebras execution occurred. The last remote free-space observation was approximately 1.018 GB before later local-only validation. The source jobs are terminated; the next saved-data work does not need the VM.
