# Two missing P2 full-row arithmetic controls

The existing P2/all-Neumaier frame997 control accepted after52 updates and57 H products, with559 logical scalar SUMs. That case and its independent saved audit are reused unchanged. Earlier full-row naive/Neumaier checkpoint controls used P1 inner projections and SciPy CSR Hp; they do not isolate arithmetic placement under the P2 all-product policy. The two cases here have not yet been executed.

| Prospective case | Hp | Hq |
|---|---|---|
| fullrow-P2-naive-all | Forward full-row naive FP32 | Forward full-row naive FP32 |
| fullrow-P2-naive-Hp-neumaier-Hq | Forward full-row naive FP32 | Forward full-row Neumaier FP32 |
| Preserved baseline, no rerun | Forward full-row Neumaier FP32 | Forward full-row Neumaier FP32 |

Only `Ops.Hproduct` is overridden. Both purposes use the exact same pinned full-row model: width1, band3000, increasing sorted column order, separately rounded FP32 products, and the sole finalized row partial without an owner merge. There is no SciPy CSR multiplication fallback in either new arm. All recurrence/vector/scalar functions remain the original P2 core. Its initial, inner search, inner residual, checkpoint charge and checkpoint gradient projections use two passes; the preserved Hp operator projection remains its original one pass. “P2” does not change that operator projection.

Frame997, the represented H32 matrix, seed0 permutation, chi/B/w, cold q=0, period16, maximum200 updates, online FP32(5e-7), independent residual/maximum-charge gates1e-6 and neutrality2^-24 are fixed. Each case has one exclusive output directory, one source attempt, a120-second outer watchdog and110-second cooperative guard. There are no retries, threshold changes, best-iterate selection or native operations. The all-Neumaier baseline is pinned by its plan, successful capture, vector archive, result, audit capture and audit identities rather than rerun.

The adapter records every requested and completed product, its actual arithmetic arm and purpose, rows and coefficient census. It preserves incomplete-call records on failure. The independent saved auditor reuses the previously checked P2 recurrence replay, conditional on saved Hp/Hq, and independently evaluates the endpoint against represented H32 in FP64 and the frozen reference. It checks both completed accepted and200-update capped outcomes; caps are scientific nonacceptance, not infrastructure failure. It does not recompute each saved H product or certify native rounding/reduction order. All outcomes are reported, including failed/incomplete ones, with the preserved baseline kept separate.

The practical question is whether compensation only on fresh checkpoints can retain accepted convergence under this matched host policy. If it can, compensating every Hp lacks support from this case. If it cannot, the all-Neumaier result gains a more specific numerical comparison. Neither outcome establishes native speed, necessity across systems, or novelty of compensated summation. Counts are logical work indicators; converting them to native cost requires measured primitives and a validated native solve.

This preparation derives the runner, freezes the prospective two-case plan and performs tiny synthetic/source tests only. Root review is required before either scientific case is launched. Expected capture names for later auditing are `capture-<case_id>-v1`; outputs are `cases/<case_id>`. No VM connection, compiler, simulator or actual frame997 solve is authorized by preparation.
