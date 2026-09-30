# Standard MINRES host control: a positive but bounded result

All **216/216 endpoints** passed independent original-H32 residual, charge and
neutrality checks. The exact dense-gather fixed-FSAI arm is faster than the
preregistered diagonal-preconditioned SciPy MINRES KKT arm on both previously
exposed sequences. This strengthens the host engineering result, not a claim
of a new solver, a strongest-CPU win, a native speedup or publication readiness.

## All matched whole-sequence costs

Instrumented host seconds, ten disjoint components, including first factor
construction and each arm's operator setup; no historical timing subtraction.

| Case | Repeat | Dense fixed FSAI | MINRES KKT |
|---|---:|---:|---:|
| Water3000 | 0 | 3.104319 | 3.893494 |
| Water3000 | 1 | 3.102175 | 3.927320 |
| Water3000 | 2 | 3.109708 | 3.991125 |
| CHO105 | 0 | 0.073272 | 0.086434 |
| CHO105 | 1 | 0.071669 | 0.086347 |
| CHO105 | 2 | 0.073835 | 0.086827 |

Reduction of medians: **20.9557806% water**, **15.2276431% CHO**. All paired
FSAI totals are smaller and the three-repeat ranges are separated. Both
prospectively declared >=10% robustness gates pass. Paired reductions are
20.2691%, 21.0104%, 22.0844% water and 15.2276%, 16.9986%, 14.9621% CHO.
Three repeats are not a confidence interval or a new independent cohort.

In repeat0, water FSAI spends0.7882692s in solve,0.4448339s in operator setup,
0.1515448s in pattern construction and0.1536013s in factor construction.
MINRES spends1.6089574s in solve and0.7436780s in operator setup, including the
required FP64 conversion/KKT/M setup. This is not merely a free-factor comparison.
Water per-sequence counts are188 H /128 PCG updates for FSAI and1117 H /976
MINRES updates for the library arm. CHO is69 H /36 updates versus880 H /768
updates. H totals include initial/symmetry/checkpoint products as applicable;
FP64 and FP32 H products, and FSAI G/GT products, are not equal-cost operations.

## What was actually held equal

Both arms use the same represented FP32 input matrices/chi, order, cold first
frame, own-history cubic prediction, output FP32 neutrality projection and
frozen FP32 Kahan online acceptance. Both pay their setup and return only after
eta<=5e-7 and xi<=2^-24. Separate original-equation checks require residual and
max charge error<=1e-6, scaled neutrality<=2^-24; reference checks remain1e-11.
Every dense-arm saved array matches its earlier accepted counterpart; factors
also match. No changed native kernel or new simulator execution is involved.

The candidate ran once, completed in28.0175860s (CPU27.53125s); outer supervisor
28.5683460s. The saved-output auditor ran once and passed within its180s cap.
Sampled RSS300,810,240 bytes is not an exact peak. No failed real campaign,
parameter search, fallback, shortened sequence or selectively omitted repeat.

## Necessary comparison limitations

MINRES is a **fixed conventional control**, not the strongest possible CPU
implementation. It uses FP64 KKT recurrence, diagonal preconditioning,
rtol1e-10 and checks the actual FP32 gate initially/every16 updates/on return.
The PCG arm has different recurrence/replacement arithmetic and richer tracing.
MINRES's internal stopping estimate is not the acceptance criterion; other
tolerances, checkpoint frequencies, scaling, preconditioners or direct/factor
reuse algorithms could change its cost. None was tuned in this campaign.
Those differences are part of the measured implementations, not eliminated
confounders for a claim about intrinsic algorithmic optimality.

The auditor recalculates original equations and all saved checkpoint gate
arithmetic/history provenance. It does **not** replay all MINRES products or
certify every internal library recurrence. Both audit and candidate are local
same-author implementations, not external replication. Dense gathering requires
a paid O(N^2) temporary (72MB on water); it does not resolve native PE memory.
There is no unseen trajectory, chemistry transfer, closed-loop MD, scaling
study, physical-WSE measurement, matched complete native FSAI control or novelty
proof. Previous failed timing gates and compilation outcomes remain intact.

## Publication implication

The most defensible direction is an auditable systems case study: fewer H
products alone do not imply lower total cost; exact factor-construction changes
can recover a repeat-consistent host benefit, and that benefit survives this
specified library control. Earlier matched Jacobi savings14.84%/11.15% and this
MINRES comparison are separate campaigns, not interchangeable absolute clocks.

This is an encouraging empirical result with reusable evidence, **not yet a
submission-ready novel-method paper**. Decisive missing work is externally
chosen/unseen sequences, multiple standard CPU baselines with explicitly paid
reuse/setup, larger-N memory/time behavior, and either a demonstrated native
implementation or an explicitly host-only paper scope. These are future
requirements, not authorization to extend the05:00 UTC research window.

See [protocol](PROTOCOL.md), source freeze and the companion complete new raw
Release. Earlier inputs, references and accepted dense traces remain in their
existing E1/E2/dense-gather Releases; they are not duplicated in this archive.
