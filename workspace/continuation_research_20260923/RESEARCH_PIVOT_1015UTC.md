# Research update, 23 September 2026, approximately 10:15 UTC

The authorization window remains open until 19:00 UTC / 22:00 Istanbul. Keep the VM on and its shutdown timer cancelled. Publication is an objective, not an established result.

## Observed bottleneck and bounded pivot

The full 3,000-row simulator completed its first update. The saved progress-v3 markers in `row_owned_1d_baseline_v1/strict_full_progress_runtime_control_v1` are: cold start 215958; H1 launch 261304; H1 callback 713048; update1 complete 736873; H2 launch 765046. Thus the first launch-to-launch interval is 503742 cycles, with 451744 cycles inside the instrumented H path (89.7%). This includes matrix/replica checks, fill, collectives, gather and arithmetic. It is not an isolated arithmetic measurement, a complete-solver profile, or a valid direct comparison to the earlier 502320-cycle Neumaier Hq interval.

The observed simulation wall cost makes a complete 52-update run impractical in its bounded window. Root selected a manual operational-budget stop, preserving all evidence and the detached result publisher. This is not evidence of numerical nonconvergence. The first stop script failed before signalling: Apptainer replaces the process-group leader command line, while the intended driver is its descendant. A read-only process check confirmed the exact group and driver; a fresh narrowly corrected stop is being prepared. Until its result and the canonical operation receipt are collected, do not start other VM compute.

## Next two VM tests

1. Same-geometry 40x25 SUM calibration, twelve timed body calls across widths1/2/3, three retained repetitions each after warmup. Corrected source candidate-v2 allows shared stored ELF images; all images retain memory checks, and logical coverage requires every one of the1000 PE outputs. This is a cost measurement, not QEq speedup.
2. Complete CHO105 frame0 cold solver comparison: strict projected formulation versus the known Gould-Hribar-Nocedal constrained residual-update formulation. Both use105 rows,35 owners on7x5,three rows/owner,4239 nonzeros,capacity196,identical H/gather,naive Hp/Neumaier Hq and unchanged acceptance gates. This enables an end-to-end native test on a second chemistry within the simulator budget. It does not demonstrate large-scale performance or constitute a publishable contribution by itself.

## Stronger host baseline

The known residual-update method accepts the3,000-row frame997 case in52 updates and5 accurate checkpoints, matching57 total H applications of the strict projected control. It reduces logical scalar SUM lanes from559 to262. Both NumPy and modeled SDK SUM associations accept. Full saved host recurrence replays independently reconstruct57 products,57 preconditioners and2,196,547 FP32 words; the source-associated replay also checks785,738 SUM additions with integer rounding. Native arithmetic, task scheduling and native convergence are still unverified. The current native source retains separate control-protected SUM calls, so its conditional call ledger is325 versus622, not205.

## Literature check and claim boundary

The CS-3 sparse-kernel study https://arxiv.org/abs/2604.27985 studies SpMM/SDDMM storage, I/O and communication. General sparse mapping, resident execution and kernel speedups are already established directions. The current research target must be total cost to an independently validated QEq solution, including stronger known solver baselines and numerical robustness. Avoid claiming the2001 residual-update algorithm, accurate residual replacement, or generic sparse mapping as new.

Existing primary references: Gould, Hribar and Nocedal (2001), https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf; QEq preconditioning study, https://epubs.siam.org/doi/10.1137/18M1224684; Mille-feuille, https://www.ssslab.cn/assets/papers/2024-yang-Millefeuille.pdf. These constrain novelty and comparisons; they do not establish our result.
