# R1 continuous temporal source window

11 September 2026. Source qualification, not an accelerator or candidate-solver experiment.

## Fixed scope

Use the existing authorized VM ubuntu@13.48.56.68. A read-only identity/resource probe has completed; no source process has started. One subsequent execution connection may create the fresh namespace /home/ubuntu/qeq-temporal-source-20260911-v1, archive the exact pinned upstream src and LICENSE into it, build a new gated exporter, and run one matched stock/exporter pair. No automatic retry, old evidence cleanup, installation, physical hardware, SDK compilation or simulator execution.

Pinned upstream commit c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf. Existing stock binary SHA256 b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b. Existing original input/data/force-field/license hashes are checked by the runner. Old source trees and binaries remain unchanged. Build uses a fresh archive, make yes-REAXFF, and make -j4 serial; its new binary hash and build logs are retained. Exact equivalence to old build flags is not assumed.

Run continuously from the original seed 4928459 to step 1016 with the same QEq and NVT fixes since zero. Preserve original temperature 300 K, damping 50 fs, timestep 0.5 fs, source QEq tolerance 1e-6 and maximum 400 iterations. Capture full operators and pre/post predictor histories at every step 997--1016 only. Treat 997--1000 as history and 1001--1016 as evaluation. This remains a development sequence of the existing water3000 family.

Both runs capture sorted id/type/position/charge/velocity dumps at step zero and 997--1016 using the pinned scalar ternary next-output expression. Thermo cadence is 100, with fields and17-digit formatting matching the prior source protocol, plus the final step1016. Neither dump scheduling nor output gating changes the integration or QEq recurrence. No split run, dump-based restart or late fix replacement is allowed.

## Resource limits

Observed read-only probe: approximately 2.894 GB free disk, four CPUs, 16 GB RAM, no matching active scientific/build jobs. These are observations at probe time, not guaranteed launch resources.

Fresh build/source cap900 MiB, returned evidence cap1300 MiB, free-space floor512 MiB. Before source runs, require1300+512 MiB free after compilation. Source archive expanded size capped at200 MiB. Stream compressed evidence directly through SSH, with no second remote archive. Original20 operator estimates total about1.13 GB uncompressed. If any disk gate fails, preserve the namespace and stop; do not delete prior evidence or silently reduce the window.

Build wall limit900 seconds, each source run420 seconds, aggregate stage CPU checked at completion and individual descendant RLIMIT_CPU900 seconds. Per-process virtual address cap6 GiB and file cap256 MiB; sampled tree caps are not hard quotas. Whole remote operation2100 seconds, transport2400 seconds, bounded termination of owned process groups, no retry. Local output is exclusive and checked against the returned manifest, with1600 MiB compressed and1300 MiB uncompressed limits.

## Acceptance and stopping

Before launch: source/synthetic tests for output gating, unchanged base calls, history serialization and input schedule; reviewed launcher and safe extraction. Freeze sources and payload hashes. The candidate overlay must recover the original exporter when marked observational additions are removed.

Execution acceptance requires successful build and two normal completed source runs, exactly20 operator files, and byte-identical retained stock/exporter state dumps. Return all logs and any failure evidence available. Do not retry a failed build or source run in this namespace.

Independent first-stage content audit then checks the exact dump and thermo schedules, agreement with preserved step0/1000 observations, sorted atom identity, source iteration counts, current charge algebra, and authentic predictor pre/post histories. Predictor reconstruction tolerance is32 times FP64 epsilon times the expression's absolute-term scale, with exact-bit agreement also reported; copied histories and cross-frame shifts must match exactly. Source charge algebra tolerance5e-12 e and absolute neutrality1e-10 e remain fixed. A history/prefix-only audit does not qualify off-diagonal coefficients, matrix definiteness or full residuals.

Full sparse operator/reconstruction qualification follows a successful lineage check before these frames enter any candidate sequence. No reference solve, warm-start candidate, anchor construction or scientific result tuning is part of this source launch. The five pending cases in the separate cold-start study remain pending and unchanged.
